"""Single-use WASI process. Never import learner source into host Python."""

import hashlib
import sys
from pathlib import Path

import wasmtime as wt

DIGEST = "e5dc5a398b07b54ea8fdb503bf68fb583d533f10ec3f930963e02b9505f7a763"
IMAGE = Path(__file__).with_name("python.cwasm")


def main():
    config = wt.Config()
    config.consume_fuel = True
    config.parallel_compilation = False
    config.cranelift_opt_level = "none"
    engine = wt.Engine(config)
    if len(sys.argv) == 3 and sys.argv[1] == "--build":
        wasm = Path(sys.argv[2]).read_bytes()
        if hashlib.sha256(wasm).hexdigest() != DIGEST:
            raise ValueError("Unexpected interpreter")
        IMAGE.write_bytes(wt.Module(engine, wasm).serialize())
        return
    module = wt.Module.deserialize_file(engine, str(IMAGE))
    store = wt.Store(engine)
    store.set_limits(memory_size=64 * 1024**2, instances=1, memories=1, table_elements=50000)
    store.set_fuel(600_000_000)
    source = sys.stdin.buffer.read(16000).decode("utf8")
    wasi = wt.WasiConfig()
    wasi.argv = ["python", "-I", "-S", "-B", "-c", source]
    # No preopened directories, environment, sockets or inherited input.
    wasi.inherit_stdout()
    wasi.inherit_stderr()
    store.set_wasi(wasi)
    linker = wt.Linker(engine)
    linker.define_wasi()
    try:
        linker.instantiate(store, module).exports(store)["_start"](store)
    except wt.ExitTrap as exc:
        sys.exit(exc.code)
    except wt.Trap:
        print("Превышен лимит вычислений или памяти.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
