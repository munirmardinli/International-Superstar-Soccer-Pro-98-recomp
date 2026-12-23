cmake_minimum_required(VERSION 3.20)
project(PSXTitle C CXX)
set(PSXRECOMP_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/psxrecomp" CACHE PATH "Shared engine")
# Keep writable files in RECOMPLAUNCHER_DATA when RecompLauncher sets it.
# A clean submodule checkout does not include this local engine change.
set(_rl_main "${PSXRECOMP_ROOT}/runtime/src/main.cpp")
file(READ "${_rl_main}" _rl_main_text)
if(NOT _rl_main_text MATCHES "recomp_launcher_data_dir")
  find_package(Git REQUIRED)
  execute_process(
    COMMAND "${GIT_EXECUTABLE}" apply --directory "${PSXRECOMP_ROOT}"
            "${CMAKE_CURRENT_SOURCE_DIR}/patches/recomplauncher-data-paths.patch"
    RESULT_VARIABLE _rl_patch
    ERROR_VARIABLE _rl_patch_err)
  if(NOT _rl_patch EQUAL 0)
    message(FATAL_ERROR "Could not apply patches/recomplauncher-data-paths.patch:\n${_rl_patch_err}")
  endif()
endif()
include("${PSXRECOMP_ROOT}/cmake/PsxTitle.cmake")
psxrecomp_add_title()
