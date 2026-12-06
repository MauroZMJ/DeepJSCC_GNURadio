/* -*- c++ -*- */
/*
 * Copyright 2024 wcosine.
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

#ifndef INCLUDED_CUSTOMMODULE_PAYLOAD_EXTRACTION_H
#define INCLUDED_CUSTOMMODULE_PAYLOAD_EXTRACTION_H

#include <gnuradio/block.h>
#include <gnuradio/customModule/api.h>

namespace gr {
namespace customModule {

class CUSTOMMODULE_API payload_extraction : virtual public block
{
public:
    typedef std::shared_ptr<payload_extraction> sptr;

    /*!
    * \param packet_len Number of symbols per packet
    * \param items_per_symbol Number of items per symbol
    * \param guard_interval Number of items between two consecutive symbols
    * \param length_tag_key Key of the frame length tag
    * \param output_symbols Output symbols (true) or items (false)?
    * \param itemsize Item size (bytes per item)
    * \param timing_tag_key The name of the tag with timing information, usually 'rx_time' or empty (this means timing info is discarded) 
    * \param samp_rate Sampling rate at the input. Necessary to calculate the rx time of packets. 
    */
    static sptr
    make(const int packet_len,
         const int items_per_symbol = 1,
         const int guard_interval = 0,
         const size_t itemsize = sizeof(gr_complex));
};

} // namespace customModule
} // namespace gr

#endif /* INCLUDED_CUSTOMMODULE_PAYLOAD_EXTRACTION_H */
