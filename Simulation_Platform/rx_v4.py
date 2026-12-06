#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#
# SPDX-License-Identifier: GPL-3.0
#
# GNU Radio Python Flow Graph
# Title: JSCC Receiver
# GNU Radio version: 3.10.7.0

from packaging.version import Version as StrictVersion
from PyQt5 import Qt
from gnuradio import qtgui
import os
import sys
sys.path.append(os.environ.get('GRC_HIER_PATH', os.path.expanduser('~/.grc_gnuradio')))

from PyQt5.QtCore import QObject, pyqtSlot
from gnuradio import blocks
from gnuradio import digital
from gnuradio import gr
from gnuradio.filter import firdes
from gnuradio.fft import window
import signal
from PyQt5 import Qt
from argparse import ArgumentParser
from gnuradio.eng_arg import eng_float, intx
from gnuradio import eng_notation
from gnuradio import myOFDM
from gnuradio import zeromq
from gnuradio.qtgui import Range, RangeWidget
from PyQt5 import QtCore
from new_hier import new_hier  # grc-generated hier_block
import numpy as np
import sip


def snipfcn_snippet_0(self):
    # 1. 保存 GRC 自动生成的原始 setter 函数
    #    注意：如果你的 ID 是 algo_select，GRC 生成的函数名就是 set_algo_select
    self._original_set_algo_select = self.set_equalizer_method

    # 2. 定义一个新的包装函数 (Wrapper)
    def my_custom_setter(val):
        # A. 先执行 GRC 原本的逻辑 (更新变量值、更新 GUI 显示等)
        self._original_set_algo_select(val)
        #print(f"Algorithm switched to: {val}")
        # B. 【核心】在这里调用你的 C++ 函数
        #    这会在运行时动态切换算法，且不销毁对象，不中断数据流
        if hasattr(self, 'static_equalizer'):
            self.static_equalizer.set_algo(val)
            # 调试打印，让你在终端看到切换成功
            #print(f"Algorithm switched to: {val}")

    # 3. 覆盖 (Monkey Patch) 实例的方法
    #    从此以后，当 Chooser 变动时，它调用的就是上面这个 my_custom_setter
    self.set_equalizer_method = my_custom_setter


def snippets_main_after_init(tb):
    snipfcn_snippet_0(tb)

class rx_v4(gr.top_block, Qt.QWidget):

    def __init__(self):
        gr.top_block.__init__(self, "JSCC Receiver", catch_exceptions=True)
        Qt.QWidget.__init__(self)
        self.setWindowTitle("JSCC Receiver")
        qtgui.util.check_set_qss()
        try:
            self.setWindowIcon(Qt.QIcon.fromTheme('gnuradio-grc'))
        except BaseException as exc:
            print(f"Qt GUI: Could not set Icon: {str(exc)}", file=sys.stderr)
        self.top_scroll_layout = Qt.QVBoxLayout()
        self.setLayout(self.top_scroll_layout)
        self.top_scroll = Qt.QScrollArea()
        self.top_scroll.setFrameStyle(Qt.QFrame.NoFrame)
        self.top_scroll_layout.addWidget(self.top_scroll)
        self.top_scroll.setWidgetResizable(True)
        self.top_widget = Qt.QWidget()
        self.top_scroll.setWidget(self.top_widget)
        self.top_layout = Qt.QVBoxLayout(self.top_widget)
        self.top_grid_layout = Qt.QGridLayout()
        self.top_layout.addLayout(self.top_grid_layout)

        self.settings = Qt.QSettings("GNU Radio", "rx_v4")

        try:
            if StrictVersion(Qt.qVersion()) < StrictVersion("5.0.0"):
                self.restoreGeometry(self.settings.value("geometry").toByteArray())
            else:
                self.restoreGeometry(self.settings.value("geometry"))
        except BaseException as exc:
            print(f"Qt GUI: Could not restore geometry: {str(exc)}", file=sys.stderr)

        ##################################################
        # Variables
        ##################################################
        self.cr = cr = 24
        self.sync_word1_0 = sync_word1_0 = [0., 0., 0., 0., 0., 0., 0., 1.41421356, 0., -1.41421356, 0., 1.41421356, 0., -1.41421356, 0., -1.41421356, 0., -1.41421356, 0., 1.41421356, 0., -1.41421356, 0., 1.41421356, 0., -1.41421356, 0., -1.41421356, 0., -1.41421356, 0., -1.41421356, 0., 1.41421356, 0., -1.41421356, 0., 1.41421356, 0., 1.41421356, 0., 1.41421356, 0., -1.41421356, 0., 1.41421356, 0., 1.41421356, 0., 1.41421356, 0., -1.41421356, 0., 1.41421356, 0., 1.41421356, 0., 1.41421356, 0., 0., 0., 0., 0., 0.]
        self.pilot_symbols = pilot_symbols = ((1, 1, 1, -1,),)
        self.pilot_carriers = pilot_carriers = ((-21, -7, 7, 21,),)
        self.packet_len = packet_len = 48*10
        self.occupied_carriers = occupied_carriers = (list(range(-26, -21)) + list(range(-20, -7)) + list(range(-6, 0)) + list(range(1, 7)) + list(range(8, 21)) + list(range(22, 27)),)
        self.fft_len = fft_len = 64
        self.JSCC_len = JSCC_len = int((512*768*3)/(16*16*3*2)*(cr*4))
        self.threshold = threshold = 0.8
        self.sync_word2 = sync_word2 = [0j, 0j, 0j, 0j, 0j, 0j, (-1+0j), (-1+0j), (-1+0j), (-1+0j), (1+0j), (1+0j), (-1+0j), (-1+0j), (-1+0j), (1+0j), (-1+0j), (1+0j), (1+0j), (1 +0j), (1+0j), (1+0j), (-1+0j), (-1+0j), (-1+0j), (-1+0j), (-1+0j), (1+0j), (-1+0j), (-1+0j), (1+0j), (-1+0j), 0j, (1+0j), (-1+0j), (1+0j), (1+0j), (1+0j), (-1+0j), (1+0j), (1+0j), (1+0j), (-1+0j), (1+0j), (1+0j), (1+0j), (1+0j), (-1+0j), (1+0j), (-1+0j), (-1+0j), (-1+0j), (1+0j), (-1+0j), (1+0j), (-1+0j), (-1+0j), (-1+0j), (-1+0j), 0j, 0j, 0j, 0j, 0j]
        self.sync_word1 = sync_word1 = [_*10 for _ in sync_word1_0]
        self.static_equalizer = static_equalizer = myOFDM.comb_equalizer(fft_len, occupied_carriers, pilot_carriers, pilot_symbols,algo='static')
        self.snr = snr = 10
        self.scale_value = scale_value = 0.6
        self.samp_rate = samp_rate = 1e6
        self.premable_zc = premable_zc = np.array([complex(np.exp(-1j * np.pi * 25 * n * (n + 1) / 128)) for n in range(128)])
        self.pack_len = pack_len = JSCC_len
        self.img_width = img_width = 768
        self.img_height = img_height = 512
        self.img_channel = img_channel = 3
        self.gain = gain = 10
        self.freq_offset = freq_offset = 0
        self.equalizer_method = equalizer_method = 'static'
        self.data_symbols = data_symbols = packet_len//48
        self.comp_ratio = comp_ratio = 1/3
        self.center_freq = center_freq = 1900000000.0

        ##################################################
        # Blocks
        ##################################################

        self._threshold_range = Range(0, 1, 100, 0.8, 100)
        self._threshold_win = RangeWidget(self._threshold_range, self.set_threshold, "Threshold", "counter", float, QtCore.Qt.Horizontal)
        self.top_layout.addWidget(self._threshold_win)
        # Create the options list
        self._samp_rate_options = [40000.0, 1000000.0, 5000000.0, 10000000.0, 20000000.0]
        # Create the labels list
        self._samp_rate_labels = ['40 KHz', '1 MHz', '5 MHz', '10 MHz', '20 MHz']
        # Create the combo box
        self._samp_rate_tool_bar = Qt.QToolBar(self)
        self._samp_rate_tool_bar.addWidget(Qt.QLabel("'samp_rate'" + ": "))
        self._samp_rate_combo_box = Qt.QComboBox()
        self._samp_rate_tool_bar.addWidget(self._samp_rate_combo_box)
        for _label in self._samp_rate_labels: self._samp_rate_combo_box.addItem(_label)
        self._samp_rate_callback = lambda i: Qt.QMetaObject.invokeMethod(self._samp_rate_combo_box, "setCurrentIndex", Qt.Q_ARG("int", self._samp_rate_options.index(i)))
        self._samp_rate_callback(self.samp_rate)
        self._samp_rate_combo_box.currentIndexChanged.connect(
            lambda i: self.set_samp_rate(self._samp_rate_options[i]))
        # Create the radio buttons
        self.top_layout.addWidget(self._samp_rate_tool_bar)
        self.zeromq_push_sink_1 = zeromq.push_sink(gr.sizeof_gr_complex, pack_len, 'tcp://127.0.0.1:5556', 10, False, (-1), True)
        self.zeromq_pull_source_0 = zeromq.pull_source(gr.sizeof_gr_complex, 1, 'tcp://127.0.0.1:5581', 100, False, (-1), False)
        self._snr_range = Range(-20, 100, 1, 10, 200)
        self._snr_win = RangeWidget(self._snr_range, self.set_snr, "SNR", "counter", float, QtCore.Qt.Horizontal)
        self.top_layout.addWidget(self._snr_win)
        self._scale_value_range = Range(0, 1, 0.01, 0.6, 200)
        self._scale_value_win = RangeWidget(self._scale_value_range, self.set_scale_value, "'scale_value'", "counter_slider", float, QtCore.Qt.Horizontal)
        self.top_layout.addWidget(self._scale_value_win)
        self.qtgui_time_sink_x_0_0_1_0 = qtgui.time_sink_f(
            1024, #size
            samp_rate, #samp_rate
            "", #name
            1, #number of inputs
            None # parent
        )
        self.qtgui_time_sink_x_0_0_1_0.set_update_time(0.10)
        self.qtgui_time_sink_x_0_0_1_0.set_y_axis(-1, 1)

        self.qtgui_time_sink_x_0_0_1_0.set_y_label('Amplitude', "")

        self.qtgui_time_sink_x_0_0_1_0.enable_tags(True)
        self.qtgui_time_sink_x_0_0_1_0.set_trigger_mode(qtgui.TRIG_MODE_TAG, qtgui.TRIG_SLOPE_POS, 0.0, 0, 0, "corr_est")
        self.qtgui_time_sink_x_0_0_1_0.enable_autoscale(False)
        self.qtgui_time_sink_x_0_0_1_0.enable_grid(False)
        self.qtgui_time_sink_x_0_0_1_0.enable_axis_labels(True)
        self.qtgui_time_sink_x_0_0_1_0.enable_control_panel(False)
        self.qtgui_time_sink_x_0_0_1_0.enable_stem_plot(False)


        labels = ['Signal 1', 'Signal 2', 'Signal 3', 'Signal 4', 'Signal 5',
            'Signal 6', 'Signal 7', 'Signal 8', 'Signal 9', 'Signal 10']
        widths = [1, 1, 1, 1, 1,
            1, 1, 1, 1, 1]
        colors = ['blue', 'red', 'green', 'black', 'cyan',
            'magenta', 'yellow', 'dark red', 'dark green', 'dark blue']
        alphas = [1.0, 1.0, 1.0, 1.0, 1.0,
            1.0, 1.0, 1.0, 1.0, 1.0]
        styles = [1, 1, 1, 1, 1,
            1, 1, 1, 1, 1]
        markers = [-1, -1, -1, -1, -1,
            -1, -1, -1, -1, -1]


        for i in range(1):
            if len(labels[i]) == 0:
                self.qtgui_time_sink_x_0_0_1_0.set_line_label(i, "Data {0}".format(i))
            else:
                self.qtgui_time_sink_x_0_0_1_0.set_line_label(i, labels[i])
            self.qtgui_time_sink_x_0_0_1_0.set_line_width(i, widths[i])
            self.qtgui_time_sink_x_0_0_1_0.set_line_color(i, colors[i])
            self.qtgui_time_sink_x_0_0_1_0.set_line_style(i, styles[i])
            self.qtgui_time_sink_x_0_0_1_0.set_line_marker(i, markers[i])
            self.qtgui_time_sink_x_0_0_1_0.set_line_alpha(i, alphas[i])

        self._qtgui_time_sink_x_0_0_1_0_win = sip.wrapinstance(self.qtgui_time_sink_x_0_0_1_0.qwidget(), Qt.QWidget)
        self.top_layout.addWidget(self._qtgui_time_sink_x_0_0_1_0_win)
        self.qtgui_time_sink_x_0_0_0 = qtgui.time_sink_c(
            1024, #size
            samp_rate, #samp_rate
            "OFDM Symbols", #name
            1, #number of inputs
            None # parent
        )
        self.qtgui_time_sink_x_0_0_0.set_update_time(0.10)
        self.qtgui_time_sink_x_0_0_0.set_y_axis(-1, 1)

        self.qtgui_time_sink_x_0_0_0.set_y_label('Amplitude', "")

        self.qtgui_time_sink_x_0_0_0.enable_tags(True)
        self.qtgui_time_sink_x_0_0_0.set_trigger_mode(qtgui.TRIG_MODE_FREE, qtgui.TRIG_SLOPE_POS, 0.0, 0, 0, "")
        self.qtgui_time_sink_x_0_0_0.enable_autoscale(False)
        self.qtgui_time_sink_x_0_0_0.enable_grid(False)
        self.qtgui_time_sink_x_0_0_0.enable_axis_labels(True)
        self.qtgui_time_sink_x_0_0_0.enable_control_panel(False)
        self.qtgui_time_sink_x_0_0_0.enable_stem_plot(False)


        labels = ['Signal 1', 'Signal 2', 'Signal 3', 'Signal 4', 'Signal 5',
            'Signal 6', 'Signal 7', 'Signal 8', 'Signal 9', 'Signal 10']
        widths = [1, 1, 1, 1, 1,
            1, 1, 1, 1, 1]
        colors = ['blue', 'red', 'green', 'black', 'cyan',
            'magenta', 'yellow', 'dark red', 'dark green', 'dark blue']
        alphas = [1.0, 1.0, 1.0, 1.0, 1.0,
            1.0, 1.0, 1.0, 1.0, 1.0]
        styles = [1, 1, 1, 1, 1,
            1, 1, 1, 1, 1]
        markers = [-1, -1, -1, -1, -1,
            -1, -1, -1, -1, -1]


        for i in range(2):
            if len(labels[i]) == 0:
                if (i % 2 == 0):
                    self.qtgui_time_sink_x_0_0_0.set_line_label(i, "Re{{Data {0}}}".format(i/2))
                else:
                    self.qtgui_time_sink_x_0_0_0.set_line_label(i, "Im{{Data {0}}}".format(i/2))
            else:
                self.qtgui_time_sink_x_0_0_0.set_line_label(i, labels[i])
            self.qtgui_time_sink_x_0_0_0.set_line_width(i, widths[i])
            self.qtgui_time_sink_x_0_0_0.set_line_color(i, colors[i])
            self.qtgui_time_sink_x_0_0_0.set_line_style(i, styles[i])
            self.qtgui_time_sink_x_0_0_0.set_line_marker(i, markers[i])
            self.qtgui_time_sink_x_0_0_0.set_line_alpha(i, alphas[i])

        self._qtgui_time_sink_x_0_0_0_win = sip.wrapinstance(self.qtgui_time_sink_x_0_0_0.qwidget(), Qt.QWidget)
        self.top_layout.addWidget(self._qtgui_time_sink_x_0_0_0_win)
        self.qtgui_time_sink_x_0_0 = qtgui.time_sink_c(
            1024, #size
            samp_rate, #samp_rate
            "Data", #name
            1, #number of inputs
            None # parent
        )
        self.qtgui_time_sink_x_0_0.set_update_time(0.10)
        self.qtgui_time_sink_x_0_0.set_y_axis(-1, 1)

        self.qtgui_time_sink_x_0_0.set_y_label('Amplitude', "")

        self.qtgui_time_sink_x_0_0.enable_tags(True)
        self.qtgui_time_sink_x_0_0.set_trigger_mode(qtgui.TRIG_MODE_FREE, qtgui.TRIG_SLOPE_POS, 0.0, 0, 0, "")
        self.qtgui_time_sink_x_0_0.enable_autoscale(False)
        self.qtgui_time_sink_x_0_0.enable_grid(False)
        self.qtgui_time_sink_x_0_0.enable_axis_labels(True)
        self.qtgui_time_sink_x_0_0.enable_control_panel(False)
        self.qtgui_time_sink_x_0_0.enable_stem_plot(False)


        labels = ['Signal 1', 'Signal 2', 'Signal 3', 'Signal 4', 'Signal 5',
            'Signal 6', 'Signal 7', 'Signal 8', 'Signal 9', 'Signal 10']
        widths = [1, 1, 1, 1, 1,
            1, 1, 1, 1, 1]
        colors = ['blue', 'red', 'green', 'black', 'cyan',
            'magenta', 'yellow', 'dark red', 'dark green', 'dark blue']
        alphas = [1.0, 1.0, 1.0, 1.0, 1.0,
            1.0, 1.0, 1.0, 1.0, 1.0]
        styles = [1, 1, 1, 1, 1,
            1, 1, 1, 1, 1]
        markers = [-1, -1, -1, -1, -1,
            -1, -1, -1, -1, -1]


        for i in range(2):
            if len(labels[i]) == 0:
                if (i % 2 == 0):
                    self.qtgui_time_sink_x_0_0.set_line_label(i, "Re{{Data {0}}}".format(i/2))
                else:
                    self.qtgui_time_sink_x_0_0.set_line_label(i, "Im{{Data {0}}}".format(i/2))
            else:
                self.qtgui_time_sink_x_0_0.set_line_label(i, labels[i])
            self.qtgui_time_sink_x_0_0.set_line_width(i, widths[i])
            self.qtgui_time_sink_x_0_0.set_line_color(i, colors[i])
            self.qtgui_time_sink_x_0_0.set_line_style(i, styles[i])
            self.qtgui_time_sink_x_0_0.set_line_marker(i, markers[i])
            self.qtgui_time_sink_x_0_0.set_line_alpha(i, alphas[i])

        self._qtgui_time_sink_x_0_0_win = sip.wrapinstance(self.qtgui_time_sink_x_0_0.qwidget(), Qt.QWidget)
        self.top_layout.addWidget(self._qtgui_time_sink_x_0_0_win)
        self.qtgui_sink_x_0 = qtgui.sink_c(
            1024, #fftsize
            window.WIN_BLACKMAN_hARRIS, #wintype
            0, #fc
            samp_rate, #bw
            "Received Signal", #name
            True, #plotfreq
            True, #plotwaterfall
            True, #plottime
            True, #plotconst
            None # parent
        )
        self.qtgui_sink_x_0.set_update_time(1.0/10)
        self._qtgui_sink_x_0_win = sip.wrapinstance(self.qtgui_sink_x_0.qwidget(), Qt.QWidget)

        self.qtgui_sink_x_0.enable_rf_freq(False)

        self.top_layout.addWidget(self._qtgui_sink_x_0_win)
        self.new_hier_0 = new_hier(
            JSCC_len=JSCC_len,
            data_symbols=data_symbols,
            fft_len=fft_len,
            occupied_carriers=occupied_carriers,
            pack_len=pack_len,
            packet_len=packet_len,
            pilot_carriers=pilot_carriers,
            pilot_symbols=pilot_symbols,
            premable_zc=premable_zc,
            static_equalizer=static_equalizer.base(),
            sync_word1_0=sync_word1_0,
            sync_word2=sync_word2,
            threshold=threshold,
        )
        self._img_width_range = Range(0, 5000, 1, 768, 200)
        self._img_width_win = RangeWidget(self._img_width_range, self.set_img_width, "Width", "counter", int, QtCore.Qt.Horizontal)
        self.top_layout.addWidget(self._img_width_win)
        self._img_height_range = Range(0, 5000, 1, 512, 200)
        self._img_height_win = RangeWidget(self._img_height_range, self.set_img_height, "Height", "counter", int, QtCore.Qt.Horizontal)
        self.top_layout.addWidget(self._img_height_win)
        self._gain_range = Range(0, 35, 1, 10, 200)
        self._gain_win = RangeWidget(self._gain_range, self.set_gain, "'gain'", "counter_slider", float, QtCore.Qt.Horizontal)
        self.top_layout.addWidget(self._gain_win)
        # Create the options list
        self._equalizer_method_options = ['static', 'wifi_phase_comp', 'wifi_phase_improve', 'wifi_phase_mmse', 'comb', 'comb_time']
        # Create the labels list
        self._equalizer_method_labels = ['Static', 'Wifi_LTF', 'Wifi_LTF_Time_Filter', 'Wifi_LTF_Filter_MMSE', 'Comb', 'Comb_2D']
        # Create the combo box
        self._equalizer_method_tool_bar = Qt.QToolBar(self)
        self._equalizer_method_tool_bar.addWidget(Qt.QLabel("Equalization" + ": "))
        self._equalizer_method_combo_box = Qt.QComboBox()
        self._equalizer_method_tool_bar.addWidget(self._equalizer_method_combo_box)
        for _label in self._equalizer_method_labels: self._equalizer_method_combo_box.addItem(_label)
        self._equalizer_method_callback = lambda i: Qt.QMetaObject.invokeMethod(self._equalizer_method_combo_box, "setCurrentIndex", Qt.Q_ARG("int", self._equalizer_method_options.index(i)))
        self._equalizer_method_callback(self.equalizer_method)
        self._equalizer_method_combo_box.currentIndexChanged.connect(
            lambda i: self.set_equalizer_method(self._equalizer_method_options[i]))
        # Create the radio buttons
        self.top_layout.addWidget(self._equalizer_method_tool_bar)
        self._cr_range = Range(1, 64, 64, 24, 200)
        self._cr_win = RangeWidget(self._cr_range, self.set_cr, "CR", "counter", int, QtCore.Qt.Horizontal)
        self.top_layout.addWidget(self._cr_win)
        self._center_freq_range = Range(1500000000.0, 6000000000.0, 100000000.0, 1900000000.0, 200)
        self._center_freq_win = RangeWidget(self._center_freq_range, self.set_center_freq, "'center_freq'", "counter_slider", float, QtCore.Qt.Horizontal)
        self.top_layout.addWidget(self._center_freq_win)
        self.blocks_stream_to_vector_0 = blocks.stream_to_vector(gr.sizeof_gr_complex*1, pack_len)


        ##################################################
        # Connections
        ##################################################
        self.connect((self.blocks_stream_to_vector_0, 0), (self.zeromq_push_sink_1, 0))
        self.connect((self.new_hier_0, 2), (self.blocks_stream_to_vector_0, 0))
        self.connect((self.new_hier_0, 2), (self.qtgui_time_sink_x_0_0, 0))
        self.connect((self.new_hier_0, 0), (self.qtgui_time_sink_x_0_0_0, 0))
        self.connect((self.new_hier_0, 1), (self.qtgui_time_sink_x_0_0_1_0, 0))
        self.connect((self.zeromq_pull_source_0, 0), (self.new_hier_0, 0))
        self.connect((self.zeromq_pull_source_0, 0), (self.qtgui_sink_x_0, 0))


    def closeEvent(self, event):
        self.settings = Qt.QSettings("GNU Radio", "rx_v4")
        self.settings.setValue("geometry", self.saveGeometry())
        self.stop()
        self.wait()

        event.accept()

    def get_cr(self):
        return self.cr

    def set_cr(self, cr):
        self.cr = cr
        self.set_JSCC_len(int((512*768*3)/(16*16*3*2)*(self.cr*4)))

    def get_sync_word1_0(self):
        return self.sync_word1_0

    def set_sync_word1_0(self, sync_word1_0):
        self.sync_word1_0 = sync_word1_0
        self.set_sync_word1([_*10 for _ in self.sync_word1_0])
        self.new_hier_0.set_sync_word1_0(self.sync_word1_0)

    def get_pilot_symbols(self):
        return self.pilot_symbols

    def set_pilot_symbols(self, pilot_symbols):
        self.pilot_symbols = pilot_symbols
        self.set_static_equalizer(myOFDM.comb_equalizer(self.fft_len, self.occupied_carriers, self.pilot_carriers, self.pilot_symbols,algo='static'))
        self.new_hier_0.set_pilot_symbols(self.pilot_symbols)

    def get_pilot_carriers(self):
        return self.pilot_carriers

    def set_pilot_carriers(self, pilot_carriers):
        self.pilot_carriers = pilot_carriers
        self.set_static_equalizer(myOFDM.comb_equalizer(self.fft_len, self.occupied_carriers, self.pilot_carriers, self.pilot_symbols,algo='static'))
        self.new_hier_0.set_pilot_carriers(self.pilot_carriers)

    def get_packet_len(self):
        return self.packet_len

    def set_packet_len(self, packet_len):
        self.packet_len = packet_len
        self.set_data_symbols(self.packet_len//48)
        self.new_hier_0.set_packet_len(self.packet_len)

    def get_occupied_carriers(self):
        return self.occupied_carriers

    def set_occupied_carriers(self, occupied_carriers):
        self.occupied_carriers = occupied_carriers
        self.set_static_equalizer(myOFDM.comb_equalizer(self.fft_len, self.occupied_carriers, self.pilot_carriers, self.pilot_symbols,algo='static'))
        self.new_hier_0.set_occupied_carriers(self.occupied_carriers)

    def get_fft_len(self):
        return self.fft_len

    def set_fft_len(self, fft_len):
        self.fft_len = fft_len
        self.set_static_equalizer(myOFDM.comb_equalizer(self.fft_len, self.occupied_carriers, self.pilot_carriers, self.pilot_symbols,algo='static'))
        self.new_hier_0.set_fft_len(self.fft_len)

    def get_JSCC_len(self):
        return self.JSCC_len

    def set_JSCC_len(self, JSCC_len):
        self.JSCC_len = JSCC_len
        self.set_pack_len(self.JSCC_len)
        self.new_hier_0.set_JSCC_len(self.JSCC_len)

    def get_threshold(self):
        return self.threshold

    def set_threshold(self, threshold):
        self.threshold = threshold
        self.new_hier_0.set_threshold(self.threshold)

    def get_sync_word2(self):
        return self.sync_word2

    def set_sync_word2(self, sync_word2):
        self.sync_word2 = sync_word2
        self.new_hier_0.set_sync_word2(self.sync_word2)

    def get_sync_word1(self):
        return self.sync_word1

    def set_sync_word1(self, sync_word1):
        self.sync_word1 = sync_word1

    def get_static_equalizer(self):
        return self.static_equalizer

    def set_static_equalizer(self, static_equalizer):
        self.static_equalizer = static_equalizer

    def get_snr(self):
        return self.snr

    def set_snr(self, snr):
        self.snr = snr

    def get_scale_value(self):
        return self.scale_value

    def set_scale_value(self, scale_value):
        self.scale_value = scale_value

    def get_samp_rate(self):
        return self.samp_rate

    def set_samp_rate(self, samp_rate):
        self.samp_rate = samp_rate
        self._samp_rate_callback(self.samp_rate)
        self.qtgui_sink_x_0.set_frequency_range(0, self.samp_rate)
        self.qtgui_time_sink_x_0_0.set_samp_rate(self.samp_rate)
        self.qtgui_time_sink_x_0_0_0.set_samp_rate(self.samp_rate)
        self.qtgui_time_sink_x_0_0_1_0.set_samp_rate(self.samp_rate)

    def get_premable_zc(self):
        return self.premable_zc

    def set_premable_zc(self, premable_zc):
        self.premable_zc = premable_zc
        self.new_hier_0.set_premable_zc(self.premable_zc)

    def get_pack_len(self):
        return self.pack_len

    def set_pack_len(self, pack_len):
        self.pack_len = pack_len
        self.new_hier_0.set_pack_len(self.pack_len)

    def get_img_width(self):
        return self.img_width

    def set_img_width(self, img_width):
        self.img_width = img_width

    def get_img_height(self):
        return self.img_height

    def set_img_height(self, img_height):
        self.img_height = img_height

    def get_img_channel(self):
        return self.img_channel

    def set_img_channel(self, img_channel):
        self.img_channel = img_channel

    def get_gain(self):
        return self.gain

    def set_gain(self, gain):
        self.gain = gain

    def get_freq_offset(self):
        return self.freq_offset

    def set_freq_offset(self, freq_offset):
        self.freq_offset = freq_offset

    def get_equalizer_method(self):
        return self.equalizer_method

    def set_equalizer_method(self, equalizer_method):
        self.equalizer_method = equalizer_method
        self._equalizer_method_callback(self.equalizer_method)

    def get_data_symbols(self):
        return self.data_symbols

    def set_data_symbols(self, data_symbols):
        self.data_symbols = data_symbols
        self.new_hier_0.set_data_symbols(self.data_symbols)

    def get_comp_ratio(self):
        return self.comp_ratio

    def set_comp_ratio(self, comp_ratio):
        self.comp_ratio = comp_ratio

    def get_center_freq(self):
        return self.center_freq

    def set_center_freq(self, center_freq):
        self.center_freq = center_freq




def main(top_block_cls=rx_v4, options=None):

    if StrictVersion("4.5.0") <= StrictVersion(Qt.qVersion()) < StrictVersion("5.0.0"):
        style = gr.prefs().get_string('qtgui', 'style', 'raster')
        Qt.QApplication.setGraphicsSystem(style)
    qapp = Qt.QApplication(sys.argv)

    tb = top_block_cls()
    snippets_main_after_init(tb)
    tb.start()

    tb.show()

    def sig_handler(sig=None, frame=None):
        tb.stop()
        tb.wait()

        Qt.QApplication.quit()

    signal.signal(signal.SIGINT, sig_handler)
    signal.signal(signal.SIGTERM, sig_handler)

    timer = Qt.QTimer()
    timer.start(500)
    timer.timeout.connect(lambda: None)

    qapp.exec_()

if __name__ == '__main__':
    main()
