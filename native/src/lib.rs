//! JNI bridge: tinyasr for the Android share-to-transcribe app.
use jni::JNIEnv;
use jni::objects::{JByteArray, JClass, JFloatArray, JString};
use jni::sys::{jfloat, jint, jlong, jstring};
use tinyasr::{Files, Models, Transcription};

/// Pin the calling thread to the biggest cores; returns how many (0: unknown).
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

/// Next piece as plain text ("\n" words become line breaks), or null at the end.
#[unsafe(no_mangle)]
pub extern "system" fn Java_com_eli_transcriber_Native_fileNext<'l>(env: JNIEnv<'l>, _: JClass<'l>, job: jlong) -> jstring {
    if job == 0 {
        return std::ptr::null_mut();
    }
    let j = unsafe { &mut *(job as *mut Job) };
    let Some(words) = j.t.next() else { return std::ptr::null_mut() };
    let mut s = String::new();
    for w in &words {
        if w.text.starts_with('\n') {
            s.push_str(&w.text);
            continue;
        }
        if !s.is_empty() && !w.join && !s.ends_with('\n') {
            s.push(' ');
        }
        s.push_str(&w.text);
    }
    env.new_string(s).map(|x| x.into_raw()).unwrap_or(std::ptr::null_mut())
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
