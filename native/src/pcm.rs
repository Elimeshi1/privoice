//! Decoded audio (any rate, any channels, int16 or float) -> mono 16 kHz int16 LE in a file, streamed.
use std::f64::consts::PI;
use std::io::Write;

fn gcd(a: usize, b: usize) -> usize { if b == 0 { a } else { gcd(b, a % b) } }

/// Streaming polyphase windowed-sinc resampler (anti-aliased when downsampling).
pub struct Resampler {
    same: bool,
    up: usize,
    down: usize,
    half: usize,
    taps: usize,
    table: Vec<f32>, // up x taps
    buf: Vec<f32>,
    base0: u64,
    next_out: u64,
    total_in: u64,
}

impl Resampler {
    pub fn new(in_rate: usize, out_rate: usize) -> Resampler {
        let g = gcd(in_rate, out_rate);
        let (up, down) = (out_rate / g, in_rate / g);
        let ratio = out_rate as f64 / in_rate as f64;
        let cutoff = ratio.min(1.0) * 0.92;
        let half = (12.0 / ratio.min(1.0)).ceil() as usize;
        let taps = 2 * half;
        let mut table = vec![0f32; if in_rate == out_rate { 0 } else { up * taps }];
        if in_rate != out_rate {
            for p in 0..up {
                let frac = p as f64 / up as f64;
                let w: Vec<f64> = (0..taps)
                    .map(|k| {
                        let d = frac - (k as f64 - half as f64 + 1.0);
                        let sinc = if d == 0.0 { 1.0 } else { (PI * cutoff * d).sin() / (PI * cutoff * d) };
                        if d.abs() >= half as f64 { 0.0 } else { sinc * (0.5 + 0.5 * (PI * d / half as f64).cos()) }
                    })
                    .collect();
                let sum: f64 = w.iter().sum();
                for k in 0..taps {
                    table[p * taps + k] = (w[k] / sum) as f32;
                }
            }
        }
        Resampler { same: in_rate == out_rate, up, down, half, taps, table, buf: Vec::new(), base0: 0, next_out: 0, total_in: 0 }
    }

    pub fn push(&mut self, x: &[f32], out: &mut Vec<f32>) {
        if self.same {
            out.extend_from_slice(x);
            return;
        }
        self.buf.extend_from_slice(x);
        self.total_in += x.len() as u64;
        self.run(out, false);
    }

    pub fn finish(&mut self, out: &mut Vec<f32>) {
        if !self.same {
            self.run(out, true);
        }
    }

    fn run(&mut self, out: &mut Vec<f32>, flush: bool) {
        let (up, down, half, taps) = (self.up as u64, self.down as u64, self.half as u64, self.taps);
        let last_out = self.total_in * up / down;
        let len = self.buf.len() as u64;
        while self.next_out < last_out {
            let pos = self.next_out * down;
            let base = pos / up;
            if !flush && base + half >= self.base0 + len {
                break;
            }
            let t = &self.table[(pos % up) as usize * taps..][..taps];
            let start = base as i64 - half as i64 + 1 - self.base0 as i64;
            let acc = if start >= 0 && start as usize + taps <= self.buf.len() {
                let x = &self.buf[start as usize..start as usize + taps];
                x.iter().zip(t).map(|(a, b)| a * b).sum::<f32>()
            } else {
                (0..taps)
                    .map(|k| {
                        let j = start + k as i64;
                        if j >= 0 && (j as usize) < self.buf.len() { self.buf[j as usize] * t[k] } else { 0.0 }
                    })
                    .sum()
            };
            out.push(acc);
            self.next_out += 1;
        }
        // keep the history the next outputs need
        let keep_from = ((self.next_out * down / up) as i64 - half as i64 + 1 - self.base0 as i64).clamp(0, len as i64) as usize;
        if keep_from > 0 {
            self.buf.drain(..keep_from);
            self.base0 += keep_from as u64;
        }
    }
}

pub struct PcmSink {
    file: std::io::BufWriter<std::fs::File>,
    rs: Resampler,
    mono: Vec<f32>,
    out: Vec<f32>,
    pub count: u64,
}

impl PcmSink {
    pub fn new(path: &str, in_rate: usize) -> std::io::Result<PcmSink> {
        Ok(PcmSink {
            file: std::io::BufWriter::with_capacity(1 << 16, std::fs::File::create(path)?),
            rs: Resampler::new(in_rate, 16000),
            mono: Vec::new(),
            out: Vec::new(),
            count: 0,
        })
    }

    /// Interleaved frames as bytes (native-endian int16, or f32 when `float`).
    pub fn push(&mut self, bytes: &[u8], float: bool, channels: usize) -> std::io::Result<()> {
        let ch = channels.max(1);
        self.mono.clear();
        if float {
            for f in bytes.chunks_exact(4 * ch) {
                let s: f32 = f.chunks_exact(4).map(|b| f32::from_ne_bytes([b[0], b[1], b[2], b[3]])).sum();
                self.mono.push(s / ch as f32);
            }
        } else {
            for f in bytes.chunks_exact(2 * ch) {
                let s: i32 = f.chunks_exact(2).map(|b| i16::from_ne_bytes([b[0], b[1]]) as i32).sum();
                self.mono.push(s as f32 / (32768.0 * ch as f32));
            }
        }
        self.out.clear();
        let mono = std::mem::take(&mut self.mono);
        self.rs.push(&mono, &mut self.out);
        self.mono = mono;
        self.write_out()
    }

    fn write_out(&mut self) -> std::io::Result<()> {
        let mut b = Vec::with_capacity(self.out.len() * 2);
        for &v in &self.out {
            b.extend_from_slice(&((v.clamp(-1.0, 1.0) * 32767.0) as i16).to_le_bytes());
        }
        self.count += self.out.len() as u64;
        self.file.write_all(&b)
    }

    pub fn finish(mut self) -> std::io::Result<u64> {
        self.out.clear();
        self.rs.finish(&mut self.out);
        self.write_out()?;
        self.file.flush()?;
        Ok(self.count)
    }
}
