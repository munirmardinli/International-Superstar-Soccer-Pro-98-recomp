/* Boundary between the prebuilt runtime and the game module.
 * The module is compiled on the player's computer with the bundled tcc.
 * Every runtime symbol the generated C uses becomes a pointer filled in
 * by the executable when the module loads. See construir_modulo.py.
 * The lists name the symbols this engine pin actually exports in the
 * player build. Inline helpers and macros stay in the headers the module
 * already includes.
 */
#ifndef ISS_MODULO_H
#define ISS_MODULO_H

#include <stdint.h>

#define ISS_MODULO_VERSAO 1u

#define ISS_MODULO_DADOS(X) \
 X(debug_cpu_ptr) \
 X(g_card_data_write_armed) \
 X(g_debug_current_func_addr) \
 X(g_debug_last_load_pc) \
 X(g_debug_last_store_pc) \
 X(g_dirty_ram_exec_page_bitmap) \
 X(g_dispatch_static_hits) \
 X(g_dma_exec_depth) \
 X(g_ds_recording) \
 X(g_event_step_conservative) \
 X(g_exc_escape_reason) \
 X(g_exception_real_epc) \
 X(g_guest_last_store_addr) \
 X(g_guest_last_store_val) \
 X(g_guest_store_count) \
 X(g_host_store_depth) \
 X(g_idle_skip_count) \
 X(g_idle_skip_cycles) \
 X(g_idle_skip_enabled) \
 X(g_idle_skip_ext) \
 X(g_idle_skip_last_pc) \
 X(g_idle_skip_last_quantum) \
 X(g_ls_mode) \
 X(g_ls_replay_active) \
 X(g_ls_suppress_record) \
 X(g_overlay_flush_pending_cycles) \
 X(g_parity_trace_armed) \
 X(g_plp_adv_calls) \
 X(g_plp_adv_max_chunk) \
 X(g_plp_adv_sum) \
 X(g_plp_cycle_diag) \
 X(g_plp_svc_calls) \
 X(g_psx_bail_anomaly) \
 X(g_psx_bail_first) \
 X(g_psx_bail_flattened) \
 X(g_psx_bail_resolved) \
 X(g_psx_bios_hle_hook) \
 X(g_psx_call_bail) \
 X(g_psx_call_hist_armed) \
 X(g_psx_cps_mode) \
 X(g_psx_cyc_batch) \
 X(g_psx_cyc_batch_limit) \
 X(g_psx_cyc_bb_defer) \
 X(g_psx_cyc_local_acc) \
 X(g_psx_debug_block_interest) \
 X(g_psx_direct_memory_stats) \
 X(g_psx_dispatch_depth) \
 X(g_psx_draw_distance_clamp) \
 X(g_psx_func_override_hook) \
 X(g_psx_gcs_batch) \
 X(g_psx_gcs_frac) \
 X(g_psx_gcs_recip_q16) \
 X(g_psx_guest_time_frozen) \
 X(g_psx_icache_active) \
 X(g_psx_icache_tv) \
 X(g_psx_last_block) \
 X(g_psx_last_fn_entry) \
 X(g_psx_load_delay) \
 X(g_psx_memory_sr_ptr) \
 X(g_psx_memory_width_stats) \
 X(g_psx_mod_guest_functions) \
 X(g_psx_overlay_watch_bitmap) \
 X(g_psx_precise_slice) \
 X(g_psx_ram) \
 X(g_psx_ram_mask) \
 X(g_psx_ram_size) \
 X(g_psx_render_pass_active) \
 X(g_psx_scratchpad) \
 X(g_psx_text_write_hi) \
 X(g_psx_text_write_lo) \
 X(g_psx_track_last_store) \
 X(g_ram_read_watch_active) \
 X(g_rfe_escape_pending) \
 X(i_mask) \
 X(psx_cycle_count) \
 X(psx_defer_switch_pending) \
 X(psx_device_service_calls) \
 X(psx_headroom_field_names) \
 X(psx_hr_bus_callbacks) \
 X(psx_hr_gpu_hold_depth) \
 X(psx_hr_gpu_hold_implicit_services) \
 X(psx_hr_interrupt_at_calls) \
 X(psx_hr_runtime_fast_loads) \
 X(psx_hr_service_deadlines) \
 X(psx_hr_service_requests) \
 X(psx_in_device_service) \
 X(psx_next_cycle_sample) \
 X(psx_next_service_cycle) \
 X(psx_pc_sample_throttle) \
 X(psx_pgxp_plain_enabled) \
 X(psx_pgxp_plain_mask) \
 X(psx_pgxp_plain_values) \
 X(psx_watchdog_throttle) \
 X(s_frame_count)

#define ISS_MODULO_FUNCOES(X) \
 X(debug_server_cyc_observe) \
 X(debug_server_log_probe) \
 X(debug_server_trace_dispatch) \
 X(debug_server_trace_write_check) \
 X(dirty_ram_dispatch) \
 X(dirty_ram_dispatch_game_direct) \
 X(dirty_ram_is_dirty) \
 X(dirty_ram_text_native_ok) \
 X(dirty_ram_text_native_ok_ranges) \
 X(dirty_ram_text_native_ok_ranges_from) \
 X(fntrace_is_game_started) \
 X(fntrace_record) \
 X(gte_canonicalize_cpu_state) \
 X(gte_execute) \
 X(gte_geometry_correction_enabled) \
 X(gte_geometry_correction_hits) \
 X(gte_geometry_correction_lookup_probe) \
 X(gte_geometry_correction_set) \
 X(gte_geometry_correction_stats) \
 X(gte_nclip_exact_sign) \
 X(gte_nclip_native_wide_previous_sign) \
 X(gte_nclip_native_wide_sign) \
 X(gte_nclip_precise_stats) \
 X(gte_precision_speculative_begin) \
 X(gte_precision_speculative_end) \
 X(gte_precision_store_word) \
 X(gte_precision_timeline_invalidate) \
 X(gte_precision_tracking_set) \
 X(gte_read_ctrl) \
 X(gte_read_data) \
 X(gte_set_display_aspect) \
 X(gte_write_ctrl) \
 X(gte_write_data) \
 X(gte_ws_configure_dome_sites) \
 X(gte_ws_set_suppress) \
 X(psx_advance_cycles_slow) \
 X(psx_arith_overflow) \
 X(psx_bail_record) \
 X(psx_break) \
 X(psx_check_interrupts) \
 X(psx_check_interrupts_at) \
 X(psx_check_interrupts_dispatch_entry) \
 X(psx_cyc_load_word_timing_only) \
 X(psx_datashard_enter) \
 X(psx_datashard_ret) \
 X(psx_devices_service_to_now) \
 X(psx_dispatch) \
 X(psx_dispatch_call) \
 X(psx_game_option_store) \
 X(psx_gte_cmd_latency) \
 X(psx_gte_read) \
 X(psx_gte_set) \
 X(psx_gte_stall) \
 X(psx_kernel_bless_dispatchable) \
 X(psx_mod_dispatch_guest_function) \
 X(psx_mod_function_entry) \
 X(psx_mod_immediate_select) \
 X(psx_mod_instruction) \
 X(psx_mod_memory_address) \
 X(psx_mod_try_function_replacement) \
 X(psx_muldiv_set) \
 X(psx_muldiv_stall) \
 X(psx_mult_latency_s) \
 X(psx_mult_latency_u) \
 X(psx_native_bad_entry) \
 X(psx_native_instruction_count_add) \
 X(psx_read_byte) \
 X(psx_read_half) \
 X(psx_read_word) \
 X(psx_restore_state_escape) \
 X(psx_slice_block_impl) \
 X(psx_syscall) \
 X(psx_unaligned_access) \
 X(psx_unknown_dispatch) \
 X(psx_vsync_query_hle_enter) \
 X(psx_vsync_query_hle_try) \
 X(psx_write_byte) \
 X(psx_write_half) \
 X(psx_write_word) \
 X(psx_ws_angle_widen) \
 X(psx_ws_aspect_cone_result) \
 X(psx_ws_backdrop_value) \
 X(psx_ws_backdrop_x) \
 X(psx_ws_bg2d_cols) \
 X(psx_ws_bg2d_startcol) \
 X(psx_ws_bg2d_startx) \
 X(psx_ws_bg2d_stream_left) \
 X(psx_ws_bg2d_stream_right) \
 X(psx_ws_bg2d_undercap) \
 X(psx_ws_clip_edge_x) \
 X(psx_ws_cull_bgez) \
 X(psx_ws_cull_bgez_hi) \
 X(psx_ws_cull_bltz) \
 X(psx_ws_cull_bltz_hi) \
 X(psx_ws_cull_keep_result) \
 X(psx_ws_cull_lui_hi) \
 X(psx_ws_cull_scale) \
 X(psx_ws_cull_slti) \
 X(psx_ws_cull_slti_lower) \
 X(psx_ws_cull_sltiu) \
 X(psx_ws_cull_sltu_band) \
 X(psx_ws_cull_sxy_and) \
 X(psx_ws_cull_vxrange) \
 X(psx_ws_cull_window_lower) \
 X(psx_ws_cull_window_upper) \
 X(psx_ws_depth_bound) \
 X(psx_ws_local_viewport_width) \
 X(psx_ws_masked_reject) \
 X(psx_ws_mmx6_bg_bufbase) \
 X(psx_ws_mmx6_bg_stage_init) \
 X(psx_ws_mmx6_bg_undercap) \
 X(psx_ws_nclip_branch) \
 X(psx_ws_plane_nx) \
 X(psx_ws_player_x_bound) \
 X(psx_ws_screen_x_bound) \
 X(psx_ws_sprite_tag) \
 X(psx_ws_sxy_read_x) \
 X(psx_ws_x_margin) \
 X(psx_ws_xclip_bound)

struct CPUState;

typedef struct IssModuloApi {
 uint32_t versao;
 uint32_t n_simbolos;
 const char *abi;
 void ***simbolos;
 int (*dispatch_game_compiled)(struct CPUState *cpu, uint32_t addr);
 int (*game_address_in_text)(uint32_t addr);
 int (*game_is_function_entry)(uint32_t addr);
 int (*game_text_native_ok)(uint32_t addr);
 int (*game_text_native_ok_full)(uint32_t addr);
} IssModuloApi;

#endif
