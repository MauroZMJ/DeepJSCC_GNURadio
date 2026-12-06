# 关于本文件的说明

在运行流图前，请在分别在 `gr-customModule`（c++编写的自定义模块）和`gr-deepJSCCModule`（python 编写的自定义模块）目录下编译安装自定义模块。

编译安装命令为 `rm -rf build && mkdir build && cd build && cmake .. && make && sudo make install && sudo ldconfig && cd ..`

如果在conda环境安装的gnuradio，对应的命令是；
md5sum /home/zhangmaojun/Desktop/JSCC_Radio/GNURADIO_related/ofdm_cosine/gr-myOFDM/include/gnuradio/myOFDM/comb_equalizer.h
1. rm -rf build
2. mkdir build
3. cd build
4. cmake -G Ninja -DCMAKE_INSTALL_PREFIX=$CONDA_PREFIX -DCMAKE_PREFIX_PATH=$CONDA_PREFIX -DLIB_SUFFIX="" ..
5. cmake --build .
6. cmake --build . --target install
