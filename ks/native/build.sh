#!/bin/bash
# builds libks.so (needs: pip install ziglang; meshoptimizer 0.25 sources in /srv/krasno/tools/meshopt)
cd "$(dirname "$0")"; O=/srv/krasno/tools/lib; mkdir -p $O
python -m ziglang c++ -target x86_64-linux-gnu.2.31 -mcpu=x86_64_v3 -O3 -ffast-math -fno-finite-math-only -fPIC -shared -fvisibility=default -DNDEBUG "-DMESHOPTIMIZER_API=__attribute__((visibility(\"default\")))" -I/srv/krasno/tools/meshopt/src ks.cpp /srv/krasno/tools/meshopt/src/{allocator,indexcodec,indexgenerator,vcacheoptimizer,vertexcodec,vertexfilter,vfetchoptimizer,overdrawoptimizer,simplifier,spatialorder,quantization}.cpp -o $O/libks.so.new && mv $O/libks.so.new $O/libks.so && ls -la $O/libks.so
