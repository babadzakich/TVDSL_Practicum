cmake_minimum_required(VERSION 3.25)
project(FunnyIR CXX)
set(FUNNY_HW4_SOURCE_DIR "${CMAKE_CURRENT_LIST_DIR}")

set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

set(CMAKE_EXPORT_COMPILE_COMMANDS YES)
enable_testing()

add_subdirectory(../Lab3/ParserLIB ParserLIB)
add_subdirectory(../Lab3/SemaLIB SemaLIB)
add_subdirectory(IRLIB)
add_subdirectory(Lab4Main)

option(FUNNY_JVM "Build the Funny JVM compiler and runner" OFF)
if(FUNNY_JVM)
  add_subdirectory(JVM)
endif()

find_program(FUNNY_Z3_EXECUTABLE z3)
if(FUNNY_Z3_EXECUTABLE)
  find_package(Python3 QUIET COMPONENTS Interpreter)
  if(Python3_Interpreter_FOUND)
    add_test(NAME funnyir_translation_validation
      COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/translation_validation/test_translation_validation.py"
              "$<TARGET_FILE:funnyir_cli>" "${FUNNY_Z3_EXECUTABLE}")
    add_test(NAME funnyir_contract_verification
      COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/verification/test_verification.py"
              "$<TARGET_FILE:funnyir_cli>" "${FUNNY_Z3_EXECUTABLE}")
  endif()
endif()
