/* -*- c++ -*- */
/*
 * Copyright 2024 wcosine.
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

#ifdef HAVE_CONFIG_H
#include "config.h"
#endif

#include "payload_extraction_impl.h"
#include <gnuradio/io_signature.h>
#include <climits>

namespace gr {
namespace customModule {

enum demux_states_t {
    STATE_FIND_TRIGGER,     
    STATE_PAYLOAD  
};

// 创建payload_extraction_impl对象
payload_extraction::sptr
payload_extraction::make(int packet_len, // 12 symbols
                         int items_per_symbol, // 64 items
                         int guard_interval, // 16 items
                         size_t itemsize // complex, 4 bytes
                         )
{
    return gnuradio::make_block_sptr<payload_extraction_impl>(packet_len,
                                                              items_per_symbol,
                                                              guard_interval,
                                                              itemsize);
}

// 根据流图中设置的参数，初始化payload_extraction_impl对象的成员变量
payload_extraction_impl::payload_extraction_impl(
    int packet_len,
    int items_per_symbol,
    int guard_interval,
    size_t itemsize)
    : block("payload_extraction",
            io_signature::make2(1, 2, itemsize, sizeof(char)), // in: complex, trigger: char
            io_signature::make(1, 1, itemsize*items_per_symbol)), // out_payload: complex vector
      d_packet_len(packet_len), // 12
      d_items_per_symbol(items_per_symbol), // 64
      d_gi(guard_interval), // 16
      d_itemsize(itemsize), // complex
      d_state(STATE_FIND_TRIGGER) // 初始状态为 STATE_FIND_TRIGGER
{
    // 异常参数提示
    if (d_packet_len < 1) {
        throw std::invalid_argument("Packet length must be at least 1 symbol.");
    }
    if (d_items_per_symbol < 1 || d_gi < 0 || d_itemsize < 1) {
        throw std::invalid_argument("Items and symbol sizes must be at least 1.");
    }
    //d_output_symbols is True
    set_relative_rate(1, (uint64_t)(d_items_per_symbol+d_gi)); // 输出速率 : 输入速率 = 1 symbol : 80 items
    set_tag_propagation_policy(TPP_DONT); // 调度器不会自动传播标签，模块可以自由为输出添加标签
}
payload_extraction_impl::~payload_extraction_impl() {}

// implement a forecast that fills in how many items on each input you need to produce noutput_items 
void payload_extraction_impl::forecast(int noutput_items, gr_vector_int& ninput_items_required)
{
    int n_items_reqd = 0;
    if (d_state == STATE_PAYLOAD) {
        n_items_reqd = d_packet_len * (d_items_per_symbol + d_gi); // STATE_PAYLOAD 状态下需要输入 12*80=960 items
    } else {
        n_items_reqd = noutput_items * (d_items_per_symbol + d_gi); // STATE_FIND_TRIGGER 状态下需要输入 noutput_items*80 items
    }

    for (unsigned i = 0; i < ninput_items_required.size(); i++) {
        ninput_items_required[i] = n_items_reqd; // in0和in1端口需要输入同样数目的items
    }
}

// 检查输出缓冲区长度是否足够
bool payload_extraction_impl::check_buffers_ready(int output_symbols_reqd,
                                                  int noutput_items,
                                                  int input_items_reqd,
                                                  gr_vector_int& ninput_items)
{
    // Check if there's enough space on the output buffer
    // 这里noutput_items指的是noutput_symbols，因为我们以symbol为单位输出
    if (noutput_items < output_symbols_reqd) { // noutput_symbols < d_packet_len
        return false;
    }
    
    // Check if there's enough items on the input
    if (input_items_reqd > ninput_items[0] || (ninput_items.size() == 2 && (input_items_reqd > ninput_items[1]))) {
        return false;
    }

    // All good
    return true;
}

// 工作函数，像状态机一样反复执行
int payload_extraction_impl::general_work(int noutput_items, // 输出item的个数
                                          gr_vector_int& ninput_items, // ninput_items[0]: in0端口item个数, ninput_items[1]: in1端口item个数
                                          gr_vector_const_void_star& input_items, // input_items[0]: in0端口所有item, input_items[1]: in1端口所有item
                                          gr_vector_void_star& output_items // output_items[0]: out0端口所有item,
                                          )
{
    const unsigned char* in = (const unsigned char*)input_items[0];
    unsigned char* out = (unsigned char*)output_items[0];

    const int n_input_items = std::min(ninput_items[0], ninput_items[1]);
    const uint64_t n_items_read_base = nitems_read(0);

    switch (d_state) {
    case STATE_FIND_TRIGGER: { // 初始状态
        const int trigger_offset = find_trigger_signal(n_input_items, // 当前输入的item总数
                                                       n_items_read_base, // 第一个item的绝对索引
                                                       ((const unsigned char*)input_items[1]));
        
        if (trigger_offset < n_input_items) {
            d_state = STATE_PAYLOAD;
        }
        consume_each(trigger_offset);
        break;
    } /* case STATE_FIND_TRIGGER */

    case STATE_PAYLOAD:
        if (check_buffers_ready(d_packet_len,
                                noutput_items,
                                d_packet_len * (d_items_per_symbol + d_gi),
                                ninput_items)) {
            // Write payload
            copy_n_symbols(in, out, n_items_read_base, d_packet_len);
            // Consume payload
            // We can't consume the full payload, because we need to hold off at least the padding value. We'll use a minimum padding of 1 item here.
            const int items_padding = 16;
            //const int items_padding = 1;
            const int items_to_consume = d_packet_len * (d_items_per_symbol + d_gi) - items_padding;
            consume_each(items_to_consume);
            set_min_noutput_items(1);
            d_state = STATE_FIND_TRIGGER;
        }
        break;

    default:
        throw std::runtime_error("invalid state");
    } /* switch */

    return WORK_CALLED_PRODUCE;
} /* general_work() */

// 找到触发信号中数值为1的位置，返回相对索引
int payload_extraction_impl::find_trigger_signal(int max_rel_offset, // n_input_items
                                                 uint64_t base_offset, // nitems_read(0)
                                                 const unsigned char* in_trigger)
{
    /*
	参数说明：
	max_rel_offset：最大的相对偏移量，即在这个范围内寻找触发信号
	base_offset：基准偏移量，是搜索的起始点，在流图中是当前输入第一个item的绝对索引
	in_trigger：指向触发信号数据的指针
    */
    int rel_offset = max_rel_offset;
    if (in_trigger) {
        for (int i = 0; i < max_rel_offset; i++) {
            if (in_trigger[i]) {
                rel_offset = i;
                break;
            }
        }
    }
    return rel_offset;
} /* find_trigger_signal() */

// 将指定长度的符号从输入端口复制到输出端口
void payload_extraction_impl::copy_n_symbols(const unsigned char* in,
                                             unsigned char* out,
                                             const uint64_t n_items_read_base, // 绝对索引
                                             int n_symbols // 12
                                             )
{
    if (d_gi) { // d_gi=guard_interval=16
        for (int i = 0; i < n_symbols; i++) {
            memcpy((void*)out,
                   (void*)(in + d_gi * d_itemsize), // 每个符号都去除掉长度为 16*4 bytes 的循环前缀
                   d_items_per_symbol * d_itemsize // 64*4 bytes, gr.complex uses 32 bits
                   );
            in += d_itemsize * (d_items_per_symbol + d_gi); // 处理完一个符号后，指针移动一个符号对应的长度
            out += d_itemsize * d_items_per_symbol;
        }
    } else {
        memcpy((void*)out,
               (void*)in,
               (n_symbols * d_items_per_symbol) * d_itemsize);
    }

    // Advance write pointers
    // Items to produce might actually be symbols
    const int items_to_produce = n_symbols;
    produce(0, items_to_produce);
} /* copy_n_symbols() */


} /* namespace customModule */
} /* namespace gr */
