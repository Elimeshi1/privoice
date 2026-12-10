fn main() {
    cc::Build::new()
        .files(["lid/tinylid.c", "lid/wasm-rt-impl.c", "lid/wasm-rt-mem-impl.c", "lid/lid_shim.c"])
        .include("lid")
        .opt_level(3)
        .flag_if_supported("-Wno-everything")
        .compile("tinylid_c");
    println!("cargo:rerun-if-changed=lid");
}
