//! JNI bridge: tinyasr for the Android share-to-transcribe app.
use jni::JNIEnv;
use jni::objects::{JByteArray, JClass, JFloatArray, JString};
use jni::sys::{jfloat, jint, jlong, jstring};
use tinyasr::{Files, Models, Transcription};

/// Pin the calling thread to the biggest cores; returns how many (0: unknown).
#[cfg(not(target_os = "android"))]
fn pin_to_big_cores() -> usize { 0 }

#[cfg(target_os = "android")]
fn pin_to_big_cores() -> usize {
    let mut caps = Vec::new();
    for i in 0..64 {
        match std::fs::read_to_string(format!("/sys/devices/system/cpu/cpu{i}/cpu_capacity")) {
            Ok(s) => caps.push(s.trim().parse::<i64>().unwrap_or(0)),
            Err(_) => break,
        }
    }
    let max = caps.iter().copied().max().unwrap_or(0);
    if max <= 0 {
        return 0;
    }
    unsafe {
        let mut set: libc::cpu_set_t = std::mem::zeroed();
        let mut big = 0;
        for (i, &c) in caps.iter().enumerate() {
            if c * 10 >= max * 9 {
                libc::CPU_SET(i, &mut set);
                big += 1;
            }
        }
        libc::sched_setaffinity(0, std::mem::size_of::<libc::cpu_set_t>(), &set);
        big
    }
}

/// Load models (uncompressed bytes). Call on the worker thread that will transcribe. Returns 0 on failure.
#[unsafe(no_mangle)]
pub extern "system" fn Java_com_eli_transcriber_Native_load<'l>(
    env: JNIEnv<'l>, _: JClass<'l>, asr: JByteArray<'l>, vad: JByteArray<'l>, para: JByteArray<'l>,
) -> jlong {
    let (Ok(a), Ok(v)) = (env.convert_byte_array(&asr), env.convert_byte_array(&vad)) else { return 0 };
    let Ok(mut m) = Models::load(Files { asr: &a, vad: &v }) else { return 0 };
    if !para.is_null() {
        if let Ok(p) = env.convert_byte_array(&para) {
            let _ = m.set_para(Some(&p));
        }
    }
    let big = pin_to_big_cores();
    m.set_threads(big.clamp(1, 4));
    Box::into_raw(Box::new(m)) as jlong
}

struct Job {
    t: Transcription<'static>,
}

#[unsafe(no_mangle)]
pub extern "system" fn Java_com_eli_transcriber_Native_fileNew<'l>(
    mut env: JNIEnv<'l>, _: JClass<'l>, models: jlong, pcm: JFloatArray<'l>, langs: JString<'l>, beam: jint,
) -> jlong {
    if models == 0 {
        return 0;
    }
    let m: &'static Models = unsafe { &*(models as *const Models) };
    let Ok(n) = env.get_array_length(&pcm) else { return 0 };
    let mut buf = vec![0f32; n as usize];
    if env.get_float_array_region(&pcm, 0, &mut buf).is_err() {
        return 0;
    }
    let langs: String = env.get_string(&langs).map(|s| s.into()).unwrap_or_default();
    let list: Vec<&str> = langs.split(',').map(str::trim).filter(|s| !s.is_empty()).collect();
    let beam = if beam > 0 { beam as usize } else { tinyasr::DEFAULT_BEAM };
    let t = Transcription::new(m, &buf, &list, beam);
    Box::into_raw(Box::new(Job { t })) as jlong
}

fn json_str(s: &str, o: &mut String) {
    o.push('"');
    for c in s.chars() {
        match c {
            '"' => o.push_str("\\\""),
            '\\' => o.push_str("\\\\"),
            '\n' => o.push_str("\\n"),
            c if (c as u32) < 0x20 => o.push_str(&format!("\\u{:04x}", c as u32)),
            c => o.push(c),
        }
    }
    o.push('"');
}

/// Next piece as JSON [{"t":text,"s":start,"e":end,"j":1 if joined}] (seconds; "\n" words mark line / paragraph
/// breaks), or null at the end.
#[unsafe(no_mangle)]
pub extern "system" fn Java_com_eli_transcriber_Native_fileNext<'l>(env: JNIEnv<'l>, _: JClass<'l>, job: jlong) -> jstring {
    if job == 0 {
        return std::ptr::null_mut();
    }
    let j = unsafe { &mut *(job as *mut Job) };
    let Some(words) = j.t.next() else { return std::ptr::null_mut() };
    let mut o = String::from("[");
    for (i, w) in words.iter().enumerate() {
        if i > 0 {
            o.push(',');
        }
        o.push_str("{\"t\":");
        json_str(&w.text, &mut o);
        o.push_str(&format!(",\"s\":{:.2},\"e\":{:.2}", w.start, w.end));
        if w.join {
            o.push_str(",\"j\":1");
        }
        o.push('}');
    }
    o.push(']');
    env.new_string(o).map(|x| x.into_raw()).unwrap_or(std::ptr::null_mut())
}

/// Like fileNew, from 16-bit little-endian mono 16 kHz PCM in a file: `count` samples from sample `offset`.
#[unsafe(no_mangle)]
pub extern "system" fn Java_com_eli_transcriber_Native_fileNewFromPcm<'l>(
    mut env: JNIEnv<'l>, _: JClass<'l>, models: jlong, path: JString<'l>, offset: jlong, count: jlong, langs: JString<'l>, beam: jint,
) -> jlong {
    use std::io::{Read, Seek, SeekFrom};
    if models == 0 {
        return 0;
    }
    let m: &'static Models = unsafe { &*(models as *const Models) };
    let path: String = match env.get_string(&path) { Ok(s) => s.into(), Err(_) => return 0 };
    let Ok(mut f) = std::fs::File::open(&path) else { return 0 };
    if f.seek(SeekFrom::Start(offset as u64 * 2)).is_err() {
        return 0;
    }
    let mut raw = vec![0u8; count as usize * 2];
    let mut got = 0;
    while got < raw.len() {
        match f.read(&mut raw[got..]) { Ok(0) => break, Ok(n) => got += n, Err(_) => return 0 }
    }
    raw.truncate(got - got % 2);
    let buf: Vec<f32> = raw.chunks_exact(2).map(|c| i16::from_le_bytes([c[0], c[1]]) as f32 / 32768.0).collect();
    drop(raw);
    let langs: String = env.get_string(&langs).map(|s| s.into()).unwrap_or_default();
    let list: Vec<&str> = langs.split(',').map(str::trim).filter(|s| !s.is_empty()).collect();
    let beam = if beam > 0 { beam as usize } else { tinyasr::DEFAULT_BEAM };
    let t = Transcription::new(m, &buf, &list, beam);
    Box::into_raw(Box::new(Job { t })) as jlong
}

#[unsafe(no_mangle)]
pub extern "system" fn Java_com_eli_transcriber_Native_fileProgress<'l>(_: JNIEnv<'l>, _: JClass<'l>, job: jlong) -> jfloat {
    if job == 0 {
        return -1.0;
    }
    let j = unsafe { &*(job as *const Job) };
    let d = j.t.duration();
    if d > 0.0 { (j.t.position() / d).min(1.0) } else { 1.0 }
}

#[unsafe(no_mangle)]
pub extern "system" fn Java_com_eli_transcriber_Native_fileFree<'l>(_: JNIEnv<'l>, _: JClass<'l>, job: jlong) {
    if job != 0 {
        drop(unsafe { Box::from_raw(job as *mut Job) });
    }
}

// ---- spoken language ID (tinylid, wasm2c) ----
unsafe extern "C" {
    fn lid_create(model: *const u8, len: usize) -> *mut core::ffi::c_void;
    fn lid_count(l: *mut core::ffi::c_void) -> i32;
    fn lid_lang(l: *mut core::ffi::c_void, i: i32, out: *mut u8);
    fn lid_predict(l: *mut core::ffi::c_void, x: *const f32, n: usize, out: *mut f32) -> i32;
    fn lid_destroy(l: *mut core::ffi::c_void);
}

pub struct Lid {
    h: *mut core::ffi::c_void,
    pub langs: Vec<String>,
}

impl Drop for Lid {
    fn drop(&mut self) {
        unsafe { lid_destroy(self.h) }
    }
}

impl Lid {
    pub fn new(model: &[u8]) -> Option<Lid> {
        let h = unsafe { lid_create(model.as_ptr(), model.len()) };
        if h.is_null() {
            return None;
        }
        let n = unsafe { lid_count(h) };
        let langs = (0..n)
            .map(|i| {
                let mut b = [0u8; 16];
                unsafe { lid_lang(h, i, b.as_mut_ptr()) };
                let e = b.iter().position(|&c| c == 0).unwrap_or(16);
                String::from_utf8_lossy(&b[..e]).into_owned()
            })
            .collect();
        Some(Lid { h, langs })
    }

    /// Probabilities per language (same order as `langs`).
    pub fn predict(&self, x: &[f32]) -> Option<Vec<f32>> {
        let mut out = vec![0f32; self.langs.len()];
        (unsafe { lid_predict(self.h, x.as_ptr(), x.len(), out.as_mut_ptr()) } == 0).then_some(out)
    }
}

/// Only the speech (as the tinylid demo): 30 ms frames 12 dB over the noise floor (>= -55 dBFS), plus 200 ms around.
pub fn speech_only(a: &[f32]) -> Vec<f32> {
    let hop = 480;
    let nf = a.len() / hop;
    if nf == 0 {
        return Vec::new();
    }
    let db: Vec<f32> = (0..nf)
        .map(|f| {
            let e: f32 = a[f * hop..(f + 1) * hop].iter().map(|v| v * v).sum();
            10.0 * (e / hop as f32 + 1e-12).log10()
        })
        .collect();
    let mut s = db.clone();
    s.sort_by(|x, y| x.partial_cmp(y).unwrap());
    let thr = (s[nf / 10] + 12.0).max(-55.0);
    let pad = 7;
    let mut keep = vec![false; nf];
    for f in 0..nf {
        if db[f] > thr {
            for g in f.saturating_sub(pad)..=(f + pad).min(nf - 1) {
                keep[g] = true;
            }
        }
    }
    let mut out = Vec::new();
    for f in 0..nf {
        if keep[f] {
            out.extend_from_slice(&a[f * hop..(f + 1) * hop]);
        }
    }
    out
}

/// Detect: returns "code:prob,code:prob,..." for the top 8 languages, from up to `sec` s of speech; null on failure.
#[unsafe(no_mangle)]
pub extern "system" fn Java_com_eli_transcriber_Native_lidLoad<'l>(env: JNIEnv<'l>, _: JClass<'l>, model: JByteArray<'l>) -> jlong {
    let Ok(m) = env.convert_byte_array(&model) else { return 0 };
    Lid::new(&m).map_or(0, |l| Box::into_raw(Box::new(l)) as jlong)
}

#[unsafe(no_mangle)]
pub extern "system" fn Java_com_eli_transcriber_Native_lidDetect<'l>(
    mut env: JNIEnv<'l>, _: JClass<'l>, lid: jlong, pcm: JFloatArray<'l>, sec: jfloat,
) -> jstring {
    if lid == 0 {
        return std::ptr::null_mut();
    }
    let l = unsafe { &*(lid as *const Lid) };
    let Ok(n) = env.get_array_length(&pcm) else { return std::ptr::null_mut() };
    let mut buf = vec![0f32; n as usize];
    if env.get_float_array_region(&pcm, 0, &mut buf).is_err() {
        return std::ptr::null_mut();
    }
    let mut sp = speech_only(&buf);
    if sp.len() < 8000 {
        sp = buf; // too little detected speech: use it all
    }
    sp.truncate((sec * 16000.0) as usize);
    let Some(p) = l.predict(&sp) else { return std::ptr::null_mut() };
    let mut idx: Vec<usize> = (0..p.len()).collect();
    idx.sort_by(|&a, &b| p[b].partial_cmp(&p[a]).unwrap());
    let s = idx.iter().take(8).map(|&i| format!("{}:{:.4}", l.langs[i], p[i])).collect::<Vec<_>>().join(",");
    env.new_string(s).map(|x| x.into_raw()).unwrap_or(std::ptr::null_mut())
}

#[cfg(test)]
mod tests {
    #[test]
    fn lid_on_test_wav() {
        let (Ok(m), Ok(w)) = (std::fs::read(std::env::var("LID_MODEL").unwrap_or_default()), std::fs::read(std::env::var("LID_WAV").unwrap_or_default())) else { return };
        let l = super::Lid::new(&m).expect("load");
        let pcm: Vec<f32> = w[44..].chunks(2).map(|c| i16::from_le_bytes([c[0], c[1]]) as f32 / 32768.0).collect();
        let t = std::time::Instant::now();
        let sp = super::speech_only(&pcm);
        let p = l.predict(&sp[..sp.len().min(16000 * 8)]).unwrap();
        let (i, best) = p.iter().enumerate().max_by(|a, b| a.1.partial_cmp(b.1).unwrap()).unwrap();
        eprintln!("{} {best} in {:?}", l.langs[i], t.elapsed());
        assert_eq!(l.langs[i], "he");
    }
}

#[unsafe(no_mangle)]
pub extern "system" fn Java_com_eli_transcriber_Native_free<'l>(_: JNIEnv<'l>, _: JClass<'l>, models: jlong) {
    if models != 0 {
        drop(unsafe { Box::from_raw(models as *mut Models) });
    }
}

/// The language code the file is being recognized in (with several: of the last piece).
#[unsafe(no_mangle)]
pub extern "system" fn Java_com_eli_transcriber_Native_fileLang<'l>(env: JNIEnv<'l>, _: JClass<'l>, job: jlong) -> jstring {
    if job == 0 {
        return std::ptr::null_mut();
    }
    let j = unsafe { &*(job as *const Job) };
    env.new_string(j.t.lang()).map(|x| x.into_raw()).unwrap_or(std::ptr::null_mut())
}

#[unsafe(no_mangle)]
pub extern "system" fn Java_com_eli_transcriber_Native_lidFree<'l>(_: JNIEnv<'l>, _: JClass<'l>, lid: jlong) {
    if lid != 0 {
        drop(unsafe { Box::from_raw(lid as *mut Lid) });
    }
}

/// The model's language codes, comma-separated.
#[unsafe(no_mangle)]
pub extern "system" fn Java_com_eli_transcriber_Native_langs<'l>(env: JNIEnv<'l>, _: JClass<'l>, models: jlong) -> jstring {
    if models == 0 {
        return std::ptr::null_mut();
    }
    let m = unsafe { &*(models as *const Models) };
    env.new_string(m.langs().join(",")).map(|x| x.into_raw()).unwrap_or(std::ptr::null_mut())
}

// ---- decoded audio -> 16 kHz PCM file ----
pub mod pcm;

#[unsafe(no_mangle)]
pub extern "system" fn Java_com_eli_transcriber_Native_pcmNew<'l>(mut env: JNIEnv<'l>, _: JClass<'l>, path: JString<'l>, rate: jint) -> jlong {
    let path: String = match env.get_string(&path) { Ok(s) => s.into(), Err(_) => return 0 };
    pcm::PcmSink::new(&path, rate.max(1) as usize).map_or(0, |s| Box::into_raw(Box::new(s)) as jlong)
}

/// `buf`: a direct ByteBuffer (MediaCodec output); `size` bytes from `offset`. False on a write error.
#[unsafe(no_mangle)]
pub extern "system" fn Java_com_eli_transcriber_Native_pcmPush<'l>(
    env: JNIEnv<'l>, _: JClass<'l>, sink: jlong, buf: jni::objects::JByteBuffer<'l>, offset: jint, size: jint, float: jni::sys::jboolean, channels: jint,
) -> jni::sys::jboolean {
    if sink == 0 {
        return 0;
    }
    let s = unsafe { &mut *(sink as *mut pcm::PcmSink) };
    let Ok(p) = env.get_direct_buffer_address(&buf) else { return 0 };
    let bytes = unsafe { std::slice::from_raw_parts(p.add(offset as usize), size as usize) };
    s.push(bytes, float != 0, channels as usize).is_ok() as jni::sys::jboolean
}

/// Flushes and closes; the number of 16 kHz samples written, or -1 on error.
#[unsafe(no_mangle)]
pub extern "system" fn Java_com_eli_transcriber_Native_pcmFinish<'l>(_: JNIEnv<'l>, _: JClass<'l>, sink: jlong) -> jlong {
    if sink == 0 {
        return -1;
    }
    let s = unsafe { Box::from_raw(sink as *mut pcm::PcmSink) };
    s.finish().map_or(-1, |n| n as jlong)
}

#[cfg(test)]
mod pcm_tests {
    #[test]
    fn resample_speed_and_dc() {
        let mut r = super::pcm::Resampler::new(22050, 16000);
        let x = vec![0.5f32; 22050 * 600]; // 10 min
        let mut out = Vec::new();
        let t = std::time::Instant::now();
        for c in x.chunks(4096) { r.push(c, &mut out); }
        r.finish(&mut out);
        eprintln!("10 min 22.05k->16k in {:?}, {} samples", t.elapsed(), out.len());
        assert!((out.len() as i64 - 16000 * 600).abs() <= 1);
        assert!((out[out.len() / 2] - 0.5).abs() < 1e-3);
    }
}

// ---- parallel long files: several sessions share one Models, one thread each ----

/// Threads per session: 0 = the default (big cores, up to 4). Only between sessions.
#[unsafe(no_mangle)]
pub extern "system" fn Java_com_eli_transcriber_Native_setThreads<'l>(_: JNIEnv<'l>, _: JClass<'l>, models: jlong, n: jint) {
    if models == 0 {
        return;
    }
    let m = unsafe { &mut *(models as *mut Models) };
    let n = if n > 0 { n as usize } else { pin_to_big_cores().clamp(1, 4) };
    m.set_threads(n);
}

/// Lets the calling thread run on every core (threads made by a pinned thread inherit its pinning).
#[unsafe(no_mangle)]
pub extern "system" fn Java_com_eli_transcriber_Native_unpin<'l>(_: JNIEnv<'l>, _: JClass<'l>) {
    #[cfg(target_os = "android")]
    unsafe {
        let mut set: libc::cpu_set_t = std::mem::zeroed();
        for i in 0..libc::CPU_SETSIZE as usize {
            libc::CPU_SET(i, &mut set);
        }
        libc::sched_setaffinity(0, std::mem::size_of::<libc::cpu_set_t>(), &set);
    }
}
