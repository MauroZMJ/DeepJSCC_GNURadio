/* -*- c++ -*- */
/*
 * Copyright 2024 wcosine.
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

#ifndef INCLUDED_CUSTOMMODULE_PAYLOAD_EXTRACTION_IMPL_H
#define INCLUDED_CUSTOMMODULE_PAYLOAD_EXTRACTION_IMPL_H

#include <gnuradio/customModule/payload_extraction.h>

namespace gr {
namespace customModule {

class payload_extraction_impl : public payload_extraction
{
private:
    int d_packet_len;                       //!< Number of bytes per packet
    int d_items_per_symbol;                 //!< Bytes per symbol
    int d_gi;                               //!< Bytes per guard interval
    size_t d_itemsize;                      //!< Bytes per item
    int d_state;                            //!< Current read state

    // Helper functions to make the state machine more readable

    //! Checks if there are enough items on the inputs and enough space on the output
    //! buffers to copy \p n_symbols symbols
    bool check_buffers_ready(int output_symbols_reqd,
                             int noutput_items,
                             int input_items_reqd,
                             gr_vector_int& ninput_items);


    //! Helper function that returns true if a trigger signal is detected.
    //  Searches input 1 (if active), then the tags. Returns the offset in the input
    //  buffer (or -1 if none is found)
    int find_trigger_signal(int noutput_items,
                            uint64_t base_offset,
                            const unsigned char* in_trigger);

    //! Copies n symbols from in to out, makes sure tags are propagated properly. Does
    //! neither consume nor produce.
    void copy_n_symbols(const unsigned char* in,
                        unsigned char* out,
                        const uint64_t n_items_read_base,
                        int n_symbols);

public:
    // 下面是一个构造函数，在每次创建类的新对象时执行，为成员变量设置初始值
    payload_extraction_impl(const int packet_len,
                            const int items_per_symbol,
                            const int guard_interval,
                            const size_t itemsize);
    ~payload_extraction_impl() override; // 析构函数，在每次类的新对象被删除后执行

    // Where all the action really happens
    void forecast(int noutput_items, gr_vector_int& ninput_items_required) override;

    int general_work(int noutput_items,
                     gr_vector_int& ninput_items,
                     gr_vector_const_void_star& input_items,
                     gr_vector_void_star& output_items) override;
};

} // namespace customModule
} // namespace gr

#endif /* INCLUDED_CUSTOMMODULE_PAYLOAD_EXTRACTION_IMPL_H */