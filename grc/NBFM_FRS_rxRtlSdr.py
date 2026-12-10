#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#
# SPDX-License-Identifier: GPL-3.0
#
# GNU Radio Python Flow Graph
# Title: NBFM FRS Rx RTL-SDR
# Description: Wideband FM receiver for RTL-SDr
# GNU Radio version: 3.10.12.0

from PyQt5 import Qt
from gnuradio import qtgui
from PyQt5 import QtCore
from gnuradio import analog
from gnuradio import audio
from gnuradio import blocks
from gnuradio import filter
from gnuradio.filter import firdes
from gnuradio import gr
from gnuradio.fft import window
import sys
import signal
from PyQt5 import Qt
from argparse import ArgumentParser
from gnuradio.eng_arg import eng_float, intx
from gnuradio import eng_notation
from gnuradio import soapy
import NBFM_FRS_rxRtlSdr_frs as frs  # embedded python module
import sip
import threading



class NBFM_FRS_rxRtlSdr(gr.top_block, Qt.QWidget):

    def __init__(self):
        gr.top_block.__init__(self, "NBFM FRS Rx RTL-SDR", catch_exceptions=True)
        Qt.QWidget.__init__(self)
        self.setWindowTitle("NBFM FRS Rx RTL-SDR")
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

        self.settings = Qt.QSettings("gnuradio/flowgraphs", "NBFM_FRS_rxRtlSdr")

        try:
            geometry = self.settings.value("geometry")
            if geometry:
                self.restoreGeometry(geometry)
        except BaseException as exc:
            print(f"Qt GUI: Could not restore geometry: {str(exc)}", file=sys.stderr)
        self.flowgraph_started = threading.Event()

        ##################################################
        # Variables
        ##################################################
        self.decSdrToDemod = decSdrToDemod = 10
        self.decDemodToAudio = decDemodToAudio = 3
        self.audioSampRate_Sps = audioSampRate_Sps = 8e3
        self.sdrSampRate_Sps = sdrSampRate_Sps = audioSampRate_Sps * decDemodToAudio * decSdrToDemod
        self.frsChannel = frsChannel = 1
        self.fmChannelWidth_Hz = fmChannelWidth_Hz = 12.5e3
        self.squelchThreshold_dB = squelchThreshold_dB = -50
        self.sdrLoCal_ppm = sdrLoCal_ppm = 0
        self.sdrGainRf_dB = sdrGainRf_dB = 20
        self.sdrFreqCenter_MHz = sdrFreqCenter_MHz = frs.channelToBaseFreq(frsChannel,462.63125,467.6250)
        self.sdrEnableBiasTeePower = sdrEnableBiasTeePower = False
        self.filterTaps = filterTaps = firdes.low_pass(1.0, sdrSampRate_Sps, fmChannelWidth_Hz / 2, fmChannelWidth_Hz / 8, window.WIN_HAMMING, 6.76)
        self.filterFreqTune_MHz = filterFreqTune_MHz = frs.channelToFrequency_Hz(frsChannel)*1E-6
        self.audioLevel_dB = audioLevel_dB = 0

        ##################################################
        # Blocks
        ##################################################

        self._squelchThreshold_dB_range = qtgui.Range(-100, 0, 1, -50, 200)
        self._squelchThreshold_dB_win = qtgui.RangeWidget(self._squelchThreshold_dB_range, self.set_squelchThreshold_dB, "Squelch Threshold (dB)", "counter_slider", float, QtCore.Qt.Horizontal)
        self.top_grid_layout.addWidget(self._squelchThreshold_dB_win, 2, 2, 1, 1)
        for r in range(2, 3):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(2, 3):
            self.top_grid_layout.setColumnStretch(c, 1)
        self._sdrLoCal_ppm_range = qtgui.Range(-20, 20, 0.1, 0, 200)
        self._sdrLoCal_ppm_win = qtgui.RangeWidget(self._sdrLoCal_ppm_range, self.set_sdrLoCal_ppm, "LO calibration (ppm)", "counter_slider", float, QtCore.Qt.Horizontal)
        self.top_grid_layout.addWidget(self._sdrLoCal_ppm_win, 2, 1, 1, 1)
        for r in range(2, 3):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(1, 2):
            self.top_grid_layout.setColumnStretch(c, 1)
        self._sdrGainRf_dB_range = qtgui.Range(0, 49.6, 0.1, 20, 200)
        self._sdrGainRf_dB_win = qtgui.RangeWidget(self._sdrGainRf_dB_range, self.set_sdrGainRf_dB, "SDR RD gain (dB)", "counter_slider", float, QtCore.Qt.Horizontal)
        self.top_grid_layout.addWidget(self._sdrGainRf_dB_win, 2, 0, 1, 1)
        for r in range(2, 3):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(0, 1):
            self.top_grid_layout.setColumnStretch(c, 1)
        self._sdrEnableBiasTeePower_choices = {'Pressed': bool(True), 'Released': bool(False)}

        _sdrEnableBiasTeePower_toggle_switch = qtgui.GrToggleSwitch(self.set_sdrEnableBiasTeePower, 'LNA bias tee power', self._sdrEnableBiasTeePower_choices, False, "red", "gray", 4, 50, 2, 1, self, 'value')
        self.sdrEnableBiasTeePower = _sdrEnableBiasTeePower_toggle_switch

        self.top_grid_layout.addWidget(_sdrEnableBiasTeePower_toggle_switch, 1, 0, 1, 1)
        for r in range(1, 2):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(0, 1):
            self.top_grid_layout.setColumnStretch(c, 1)
        self._audioLevel_dB_range = qtgui.Range(-60, 12, 0.1, 0, 200)
        self._audioLevel_dB_win = qtgui.RangeWidget(self._audioLevel_dB_range, self.set_audioLevel_dB, "Audio level (dB)", "counter_slider", float, QtCore.Qt.Horizontal)
        self.top_grid_layout.addWidget(self._audioLevel_dB_win, 1, 2, 1, 1)
        for r in range(1, 2):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(2, 3):
            self.top_grid_layout.setColumnStretch(c, 1)
        self.ssi_dBFS = qtgui.number_sink(
            gr.sizeof_float,
            0,
            qtgui.NUM_GRAPH_HORIZ,
            1,
            None # parent
        )
        self.ssi_dBFS.set_update_time(0.10)
        self.ssi_dBFS.set_title("SSI (dBFS)")

        labels = ['', '', '', '', '',
            '', '', '', '', '']
        units = ['', '', '', '', '',
            '', '', '', '', '']
        colors = [("black", "black"), ("black", "black"), ("black", "black"), ("black", "black"), ("black", "black"),
            ("black", "black"), ("black", "black"), ("black", "black"), ("black", "black"), ("black", "black")]
        factor = [1, 1, 1, 1, 1,
            1, 1, 1, 1, 1]

        for i in range(1):
            self.ssi_dBFS.set_min(i, -60)
            self.ssi_dBFS.set_max(i, 0)
            self.ssi_dBFS.set_color(i, colors[i][0], colors[i][1])
            if len(labels[i]) == 0:
                self.ssi_dBFS.set_label(i, "Data {0}".format(i))
            else:
                self.ssi_dBFS.set_label(i, labels[i])
            self.ssi_dBFS.set_unit(i, units[i])
            self.ssi_dBFS.set_factor(i, factor[i])

        self.ssi_dBFS.enable_autoscale(False)
        self._ssi_dBFS_win = sip.wrapinstance(self.ssi_dBFS.qwidget(), Qt.QWidget)
        self.top_layout.addWidget(self._ssi_dBFS_win)
        self.soapy_rtlsdr_source_0 = None
        dev = 'driver=rtlsdr'
        stream_args = 'bufflen=16384'
        tune_args = ['']
        settings = ['']

        def _set_soapy_rtlsdr_source_0_gain_mode(channel, agc):
            self.soapy_rtlsdr_source_0.set_gain_mode(channel, agc)
            if not agc:
                  self.soapy_rtlsdr_source_0.set_gain(channel, self._soapy_rtlsdr_source_0_gain_value)
        self.set_soapy_rtlsdr_source_0_gain_mode = _set_soapy_rtlsdr_source_0_gain_mode

        def _set_soapy_rtlsdr_source_0_gain(channel, name, gain):
            self._soapy_rtlsdr_source_0_gain_value = gain
            if not self.soapy_rtlsdr_source_0.get_gain_mode(channel):
                self.soapy_rtlsdr_source_0.set_gain(channel, gain)
        self.set_soapy_rtlsdr_source_0_gain = _set_soapy_rtlsdr_source_0_gain

        def _set_soapy_rtlsdr_source_0_bias(bias):
            if 'biastee' in self._soapy_rtlsdr_source_0_setting_keys:
                self.soapy_rtlsdr_source_0.write_setting('biastee', bias)
        self.set_soapy_rtlsdr_source_0_bias = _set_soapy_rtlsdr_source_0_bias

        self.soapy_rtlsdr_source_0 = soapy.source(dev, "fc32", 1, '',
                                  stream_args, tune_args, settings)

        self._soapy_rtlsdr_source_0_setting_keys = [a.key for a in self.soapy_rtlsdr_source_0.get_setting_info()]

        self.soapy_rtlsdr_source_0.set_sample_rate(0, sdrSampRate_Sps)
        self.soapy_rtlsdr_source_0.set_frequency(0, ( (sdrFreqCenter_MHz * 1e6) * (1 - sdrLoCal_ppm/1e6)))
        self.soapy_rtlsdr_source_0.set_frequency_correction(0, 0)
        self.set_soapy_rtlsdr_source_0_bias(bool(sdrEnableBiasTeePower))
        self._soapy_rtlsdr_source_0_gain_value = sdrGainRf_dB
        self.set_soapy_rtlsdr_source_0_gain_mode(0, bool(False))
        self.set_soapy_rtlsdr_source_0_gain(0, 'TUNER', sdrGainRf_dB)
        self.qtgui_sink_x_2 = qtgui.sink_f(
            1024, #fftsize
            window.WIN_BLACKMAN_hARRIS, #wintype
            0, #fc
            audioSampRate_Sps, #bw
            "Audio Output", #name
            True, #plotfreq
            True, #plotwaterfall
            True, #plottime
            True, #plotconst
            None # parent
        )
        self.qtgui_sink_x_2.set_update_time(1.0/10)
        self._qtgui_sink_x_2_win = sip.wrapinstance(self.qtgui_sink_x_2.qwidget(), Qt.QWidget)

        self.qtgui_sink_x_2.enable_rf_freq(False)

        self.top_grid_layout.addWidget(self._qtgui_sink_x_2_win, 0, 2, 1, 1)
        for r in range(0, 1):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(2, 3):
            self.top_grid_layout.setColumnStretch(c, 1)
        self.qtgui_sink_x_1 = qtgui.sink_c(
            1024, #fftsize
            window.WIN_BLACKMAN_hARRIS, #wintype
            0, #fc
            (sdrSampRate_Sps / decSdrToDemod), #bw
            "Filter Output", #name
            True, #plotfreq
            True, #plotwaterfall
            True, #plottime
            True, #plotconst
            None # parent
        )
        self.qtgui_sink_x_1.set_update_time(1.0/10)
        self._qtgui_sink_x_1_win = sip.wrapinstance(self.qtgui_sink_x_1.qwidget(), Qt.QWidget)

        self.qtgui_sink_x_1.enable_rf_freq(False)

        self.top_grid_layout.addWidget(self._qtgui_sink_x_1_win, 0, 1, 1, 1)
        for r in range(0, 1):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(1, 2):
            self.top_grid_layout.setColumnStretch(c, 1)
        self.qtgui_sink_x_0 = qtgui.sink_c(
            1024, #fftsize
            window.WIN_BLACKMAN_hARRIS, #wintype
            (sdrFreqCenter_MHz * 1e6), #fc
            sdrSampRate_Sps, #bw
            "SDR output", #name
            True, #plotfreq
            True, #plotwaterfall
            True, #plottime
            True, #plotconst
            None # parent
        )
        self.qtgui_sink_x_0.set_update_time(1.0/10)
        self._qtgui_sink_x_0_win = sip.wrapinstance(self.qtgui_sink_x_0.qwidget(), Qt.QWidget)

        self.qtgui_sink_x_0.enable_rf_freq(False)

        self.top_grid_layout.addWidget(self._qtgui_sink_x_0_win, 0, 0, 1, 1)
        for r in range(0, 1):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(0, 1):
            self.top_grid_layout.setColumnStretch(c, 1)
        self._frsChannel_range = qtgui.Range(1, 22, 1, 1, 200)
        self._frsChannel_win = qtgui.RangeWidget(self._frsChannel_range, self.set_frsChannel, "FRS channel", "counter_slider", int, QtCore.Qt.Horizontal)
        self.top_grid_layout.addWidget(self._frsChannel_win, 1, 1, 1, 1)
        for r in range(1, 2):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(1, 2):
            self.top_grid_layout.setColumnStretch(c, 1)
        self.freq_xlating_fir_filter_xxx_0 = filter.freq_xlating_fir_filter_ccc(decSdrToDemod, filterTaps, ((filterFreqTune_MHz - sdrFreqCenter_MHz) * 1e6), sdrSampRate_Sps)
        self.blocks_wavfile_sink_0 = blocks.wavfile_sink(
            'WBFM_stero_recorded.wav',
            1,
            int(audioSampRate_Sps),
            blocks.FORMAT_WAV,
            blocks.FORMAT_PCM_16,
            False
            )
        self.blocks_rms_xx_0 = blocks.rms_cf(0.0001)
        self.blocks_nlog10_ff_0 = blocks.nlog10_ff(20, 1, 0)
        self.blocks_mute_xx_0 = blocks.mute_ff(bool(False))
        self.blocks_multiply_const_vxx_0 = blocks.multiply_const_ff((2**(audioLevel_dB / 6)))
        self.audio_sink_0 = audio.sink(int(audioSampRate_Sps), 'pulse', True)
        self.analog_simple_squelch_cc_0 = analog.simple_squelch_cc(squelchThreshold_dB, (1e-3))
        self.analog_nbfm_rx_0 = analog.nbfm_rx(
        	audio_rate=int(audioSampRate_Sps),
        	quad_rate=(int(sdrSampRate_Sps / decSdrToDemod)),
        	tau=(75e-6),
        	max_dev=2.5e3,
          )


        ##################################################
        # Connections
        ##################################################
        self.connect((self.analog_nbfm_rx_0, 0), (self.blocks_mute_xx_0, 0))
        self.connect((self.analog_simple_squelch_cc_0, 0), (self.analog_nbfm_rx_0, 0))
        self.connect((self.blocks_multiply_const_vxx_0, 0), (self.audio_sink_0, 0))
        self.connect((self.blocks_multiply_const_vxx_0, 0), (self.blocks_wavfile_sink_0, 0))
        self.connect((self.blocks_multiply_const_vxx_0, 0), (self.qtgui_sink_x_2, 0))
        self.connect((self.blocks_mute_xx_0, 0), (self.blocks_multiply_const_vxx_0, 0))
        self.connect((self.blocks_nlog10_ff_0, 0), (self.ssi_dBFS, 0))
        self.connect((self.blocks_rms_xx_0, 0), (self.blocks_nlog10_ff_0, 0))
        self.connect((self.freq_xlating_fir_filter_xxx_0, 0), (self.analog_simple_squelch_cc_0, 0))
        self.connect((self.freq_xlating_fir_filter_xxx_0, 0), (self.blocks_rms_xx_0, 0))
        self.connect((self.freq_xlating_fir_filter_xxx_0, 0), (self.qtgui_sink_x_1, 0))
        self.connect((self.soapy_rtlsdr_source_0, 0), (self.freq_xlating_fir_filter_xxx_0, 0))
        self.connect((self.soapy_rtlsdr_source_0, 0), (self.qtgui_sink_x_0, 0))


    def closeEvent(self, event):
        self.settings = Qt.QSettings("gnuradio/flowgraphs", "NBFM_FRS_rxRtlSdr")
        self.settings.setValue("geometry", self.saveGeometry())
        self.stop()
        self.wait()

        event.accept()

    def get_decSdrToDemod(self):
        return self.decSdrToDemod

    def set_decSdrToDemod(self, decSdrToDemod):
        self.decSdrToDemod = decSdrToDemod
        self.set_sdrSampRate_Sps(self.audioSampRate_Sps * self.decDemodToAudio * self.decSdrToDemod)
        self.qtgui_sink_x_1.set_frequency_range(0, (self.sdrSampRate_Sps / self.decSdrToDemod))

    def get_decDemodToAudio(self):
        return self.decDemodToAudio

    def set_decDemodToAudio(self, decDemodToAudio):
        self.decDemodToAudio = decDemodToAudio
        self.set_sdrSampRate_Sps(self.audioSampRate_Sps * self.decDemodToAudio * self.decSdrToDemod)

    def get_audioSampRate_Sps(self):
        return self.audioSampRate_Sps

    def set_audioSampRate_Sps(self, audioSampRate_Sps):
        self.audioSampRate_Sps = audioSampRate_Sps
        self.set_sdrSampRate_Sps(self.audioSampRate_Sps * self.decDemodToAudio * self.decSdrToDemod)
        self.qtgui_sink_x_2.set_frequency_range(0, self.audioSampRate_Sps)

    def get_sdrSampRate_Sps(self):
        return self.sdrSampRate_Sps

    def set_sdrSampRate_Sps(self, sdrSampRate_Sps):
        self.sdrSampRate_Sps = sdrSampRate_Sps
        self.set_filterTaps(firdes.low_pass(1.0, self.sdrSampRate_Sps, self.fmChannelWidth_Hz / 2, self.fmChannelWidth_Hz / 8, window.WIN_HAMMING, 6.76))
        self.qtgui_sink_x_0.set_frequency_range((self.sdrFreqCenter_MHz * 1e6), self.sdrSampRate_Sps)
        self.qtgui_sink_x_1.set_frequency_range(0, (self.sdrSampRate_Sps / self.decSdrToDemod))
        self.soapy_rtlsdr_source_0.set_sample_rate(0, self.sdrSampRate_Sps)

    def get_frsChannel(self):
        return self.frsChannel

    def set_frsChannel(self, frsChannel):
        self.frsChannel = frsChannel
        self.set_filterFreqTune_MHz(frs.channelToFrequency_Hz(self.frsChannel)*1E-6)
        self.set_sdrFreqCenter_MHz(frs.channelToBaseFreq(self.frsChannel,462.63125,467.6250))

    def get_fmChannelWidth_Hz(self):
        return self.fmChannelWidth_Hz

    def set_fmChannelWidth_Hz(self, fmChannelWidth_Hz):
        self.fmChannelWidth_Hz = fmChannelWidth_Hz
        self.set_filterTaps(firdes.low_pass(1.0, self.sdrSampRate_Sps, self.fmChannelWidth_Hz / 2, self.fmChannelWidth_Hz / 8, window.WIN_HAMMING, 6.76))

    def get_squelchThreshold_dB(self):
        return self.squelchThreshold_dB

    def set_squelchThreshold_dB(self, squelchThreshold_dB):
        self.squelchThreshold_dB = squelchThreshold_dB
        self.analog_simple_squelch_cc_0.set_threshold(self.squelchThreshold_dB)

    def get_sdrLoCal_ppm(self):
        return self.sdrLoCal_ppm

    def set_sdrLoCal_ppm(self, sdrLoCal_ppm):
        self.sdrLoCal_ppm = sdrLoCal_ppm
        self.soapy_rtlsdr_source_0.set_frequency(0, ( (self.sdrFreqCenter_MHz * 1e6) * (1 - self.sdrLoCal_ppm/1e6)))

    def get_sdrGainRf_dB(self):
        return self.sdrGainRf_dB

    def set_sdrGainRf_dB(self, sdrGainRf_dB):
        self.sdrGainRf_dB = sdrGainRf_dB
        self.set_soapy_rtlsdr_source_0_gain(0, 'TUNER', self.sdrGainRf_dB)

    def get_sdrFreqCenter_MHz(self):
        return self.sdrFreqCenter_MHz

    def set_sdrFreqCenter_MHz(self, sdrFreqCenter_MHz):
        self.sdrFreqCenter_MHz = sdrFreqCenter_MHz
        self.freq_xlating_fir_filter_xxx_0.set_center_freq(((self.filterFreqTune_MHz - self.sdrFreqCenter_MHz) * 1e6))
        self.qtgui_sink_x_0.set_frequency_range((self.sdrFreqCenter_MHz * 1e6), self.sdrSampRate_Sps)
        self.soapy_rtlsdr_source_0.set_frequency(0, ( (self.sdrFreqCenter_MHz * 1e6) * (1 - self.sdrLoCal_ppm/1e6)))

    def get_sdrEnableBiasTeePower(self):
        return self.sdrEnableBiasTeePower

    def set_sdrEnableBiasTeePower(self, sdrEnableBiasTeePower):
        self.sdrEnableBiasTeePower = sdrEnableBiasTeePower
        self.set_soapy_rtlsdr_source_0_bias(self.sdrEnableBiasTeePower)

    def get_filterTaps(self):
        return self.filterTaps

    def set_filterTaps(self, filterTaps):
        self.filterTaps = filterTaps
        self.freq_xlating_fir_filter_xxx_0.set_taps(self.filterTaps)

    def get_filterFreqTune_MHz(self):
        return self.filterFreqTune_MHz

    def set_filterFreqTune_MHz(self, filterFreqTune_MHz):
        self.filterFreqTune_MHz = filterFreqTune_MHz
        self.freq_xlating_fir_filter_xxx_0.set_center_freq(((self.filterFreqTune_MHz - self.sdrFreqCenter_MHz) * 1e6))

    def get_audioLevel_dB(self):
        return self.audioLevel_dB

    def set_audioLevel_dB(self, audioLevel_dB):
        self.audioLevel_dB = audioLevel_dB
        self.blocks_multiply_const_vxx_0.set_k((2**(self.audioLevel_dB / 6)))




def main(top_block_cls=NBFM_FRS_rxRtlSdr, options=None):

    qapp = Qt.QApplication(sys.argv)

    tb = top_block_cls()

    tb.start()
    tb.flowgraph_started.set()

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
