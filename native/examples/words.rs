// words <asr.tzf> <vad.onnx> <pcm s16le 16k> [lang]
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let asr = std::fs::read(&a[1]).unwrap();
    let vad = std::fs::read(&a[2]).unwrap();
    let raw = std::fs::read(&a[3]).unwrap();
    let lang = a.get(4).cloned().unwrap_or("he".into());
    let mut pcm: Vec<f32> = raw.chunks_exact(2).map(|b| i16::from_le_bytes([b[0], b[1]]) as f32 / 32768.0).collect();
    if std::env::var("TG").is_ok() {
        // Telegram's path: 48 kHz, every 3 samples averaged
        pcm = pcm.chunks_exact(3).map(|c| (c[0] + c[1] + c[2]) / 3.0).collect();
    } else if let Ok(r) = std::env::var("FROM_RATE") {
        // the app's path: decoded rate -> our resampler -> int16
        let mut rs = transcriber_jni::pcm::Resampler::new(r.parse().unwrap(), 16000);
        let mut out = Vec::new();
        for c in pcm.chunks(4096) { rs.push(c, &mut out); }
        rs.finish(&mut out);
        pcm = out.iter().map(|v| ((v.clamp(-1.0, 1.0) * 32767.0) as i16) as f32 / 32768.0).collect();
    }
    let m = tinyasr::Models::load(tinyasr::Files { asr: &asr, vad: &vad }).unwrap();
    for piece in tinyasr::Transcription::new(&m, &pcm, &[lang.as_str()], std::env::var("BEAM").ok().map(|b| b.parse().unwrap()).unwrap_or(tinyasr::DEFAULT_BEAM)) {
        let line: Vec<String> = piece.iter().map(|w| format!("{}", w.text)).collect();
        if let (Some(f), Some(l)) = (piece.first(), piece.last()) { println!("[{:6.2}-{:6.2}] {}", f.start, l.end, line.join(" ")); }
    }
}
