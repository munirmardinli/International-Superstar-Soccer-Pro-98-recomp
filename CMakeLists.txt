cmake_minimum_required(VERSION 3.20)
project(PSXTitle C CXX)
set(PSXRECOMP_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/psxrecomp" CACHE PATH "Shared engine")
# Keep writable files in RECOMPLAUNCHER_DATA when RecompLauncher sets it.
# A clean engine checkout does not include this local change. Apply it with
# Python: a Steam Deck often has no git, and git apply rejects an absolute
# --directory.
set(_rl_main "${PSXRECOMP_ROOT}/runtime/src/main.cpp")
set(_rl_binds "${PSXRECOMP_ROOT}/runtime/src/psx_keybinds.c")
file(READ "${_rl_main}" _rl_main_text)
file(READ "${_rl_binds}" _rl_binds_text)
if(NOT _rl_main_text MATCHES "recomp_launcher_data_dir" OR NOT _rl_binds_text MATCHES "RECOMPLAUNCHER_DATA")
  if(Python3_EXECUTABLE)
    set(_rl_python "${Python3_EXECUTABLE}")
  else()
    find_package(Python3 3.9 REQUIRED COMPONENTS Interpreter)
    set(_rl_python "${Python3_EXECUTABLE}")
  endif()
  execute_process(
    COMMAND "${_rl_python}" "${CMAKE_CURRENT_SOURCE_DIR}/tools/apply_data_patch.py"
            --engine "${PSXRECOMP_ROOT}"
    RESULT_VARIABLE _rl_patch
    ERROR_VARIABLE _rl_patch_err
    OUTPUT_VARIABLE _rl_patch_out)
  if(NOT _rl_patch EQUAL 0)
    message(FATAL_ERROR "Could not apply patches/recomplauncher-data-paths.patch:\n${_rl_patch_out}${_rl_patch_err}")
  endif()
endif()
include("${PSXRECOMP_ROOT}/cmake/PsxTitle.cmake")
psxrecomp_add_title()
