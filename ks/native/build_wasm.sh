#!/bin/bash
cd "$(dirname "$0")/../../web/engine"; python -m ziglang cc -target wasm32-freestanding -O3 -msimd128 -nostdlib -fvisibility=hidden -Wl,--no-entry -Wl,--export-dynamic -Wl,--export=alloc,--export=reset,--export=half,--export=enc src/bc.c -o bc.wasm && ls -la bc.wasm
