// compare our 48k->16k with a reference 16k file: SNR and gain
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let rd = |p: &str| -> Vec<f32> { std::fs::read(p).unwrap().chunks_exact(2).map(|b| i16::from_le_bytes([b[0], b[1]]) as f32 / 32768.0).collect() };
    let x48 = rd(&a[1]); let r16 = rd(&a[2]);
    let mut rs = transcriber_jni::pcm::Resampler::new(48000, 16000);
    let mut o = Vec::new(); for c in x48.chunks(4096) { rs.push(c, &mut o); } rs.finish(&mut o);
    for lag in -3i64..=3 {
        let (mut e, mut s, mut d) = (0f64, 0f64, 0f64);
        for i in 1000..(r16.len().min(o.len()) - 1000) {
            let j = (i as i64 + lag) as usize; let (p, q) = (o[j] as f64, r16[i] as f64);
            e += (p - q) * (p - q); s += q * q; d += p * q;
        }
        println!("lag {lag}: snr {:.1} dB gain {:.3} len {} vs {}", 10.0 * (s / e).log10(), d / s, o.len(), r16.len());
    }
}
