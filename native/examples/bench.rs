// bench <asr.tzf> <vad.onnx> <pcm s16le 16k> <seconds> <workers> <threads>
use std::time::Instant;
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let asr = std::fs::read(&a[1]).unwrap();
    let vad = std::fs::read(&a[2]).unwrap();
    let raw = std::fs::read(&a[3]).unwrap();
    let secs: usize = a[4].parse().unwrap();
    let workers: usize = a[5].parse().unwrap();
    let threads: usize = a[6].parse().unwrap();
    let pcm: Vec<f32> = raw.chunks_exact(2).take(secs * 16000).map(|b| i16::from_le_bytes([b[0], b[1]]) as f32 / 32768.0).collect();
    let mut m = tinyasr::Models::load(tinyasr::Files { asr: &asr, vad: &vad }).unwrap();
    m.set_threads(threads);
    let n = pcm.len().div_ceil(workers);
    let t = Instant::now();
    let words: usize = std::thread::scope(|s| {
        let hs: Vec<_> = pcm.chunks(n).map(|c| { let m = &m; s.spawn(move || {
            tinyasr::Transcription::new(m, c, &["en"], tinyasr::DEFAULT_BEAM).map(|w| w.len()).sum::<usize>()
        }) }).collect();
        hs.into_iter().map(|h| h.join().unwrap()).sum()
    });
    let e = t.elapsed().as_secs_f32();
    println!("{secs}s audio, {workers} workers x {threads} threads: {e:.1}s ({:.0}x realtime), {words} words", secs as f32 / e);
}
