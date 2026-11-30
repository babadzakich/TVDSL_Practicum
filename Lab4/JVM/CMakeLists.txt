find_package(Java 17 REQUIRED COMPONENTS Development)
find_package(Python3 REQUIRED COMPONENTS Interpreter)

set(FUNNY_JVM_ASM_JAR "" CACHE FILEPATH "Path to the ASM core JAR")
set(FUNNY_JVM_GSON_JAR "" CACHE FILEPATH "Path to the Gson JAR")
set(FUNNY_JVM_RUNTIME_CLASSPATH "" CACHE STRING "Classpath of the course's ImmutableIntArray for tests")
foreach(dependency IN ITEMS ASM GSON)
  if(NOT EXISTS "${FUNNY_JVM_${dependency}_JAR}" OR IS_DIRECTORY "${FUNNY_JVM_${dependency}_JAR}")
    message(FATAL_ERROR "Set FUNNY_JVM_${dependency}_JAR to the ${dependency} JAR path (see docs/jvm.md).")
  endif()
endforeach()

set(java_sources
  "${CMAKE_CURRENT_SOURCE_DIR}/src/funny/jvm/BytecodeCompiler.java"
  "${CMAKE_CURRENT_SOURCE_DIR}/src/funny/jvm/CompilerMain.java"
  "${CMAKE_CURRENT_SOURCE_DIR}/src/funny/jvm/RuntimeRunner.java"
  "${CMAKE_CURRENT_SOURCE_DIR}/src/funny/jvm/TuplePojo.java"
)
set(java_classes "${CMAKE_CURRENT_BINARY_DIR}/classes")
set(compiler_jar "${CMAKE_CURRENT_BINARY_DIR}/funnyjvm.jar")
set(dependency_classpath "${FUNNY_JVM_ASM_JAR}:${FUNNY_JVM_GSON_JAR}")

add_custom_command(OUTPUT "${compiler_jar}"
  COMMAND "${CMAKE_COMMAND}" -E make_directory "${java_classes}"
  COMMAND "${Java_JAVAC_EXECUTABLE}" --release 17 -encoding UTF-8 -Xlint:all,-classfile
          -classpath "${dependency_classpath}" -d "${java_classes}" ${java_sources}
  COMMAND "${Java_JAR_EXECUTABLE}" --create --file "${compiler_jar}" -C "${java_classes}" .
  DEPENDS ${java_sources} "${FUNNY_JVM_ASM_JAR}" "${FUNNY_JVM_GSON_JAR}"
  VERBATIM
)
add_custom_target(funnyjvm ALL DEPENDS "${compiler_jar}")
add_dependencies(funnyjvm funnyir_cli)

set(launcher "${PROJECT_BINARY_DIR}/funnyjvm")
get_property(multi_config GLOBAL PROPERTY GENERATOR_IS_MULTI_CONFIG)
if(multi_config)
  set(launcher "${PROJECT_BINARY_DIR}/$<CONFIG>/funnyjvm")
endif()
configure_file(funnyjvm.in funnyjvm.configured @ONLY)
file(GENERATE OUTPUT "${launcher}" INPUT "${CMAKE_CURRENT_BINARY_DIR}/funnyjvm.configured"
  FILE_PERMISSIONS OWNER_READ OWNER_WRITE OWNER_EXECUTE GROUP_READ GROUP_EXECUTE WORLD_READ WORLD_EXECUTE)

get_filename_component(jdk_bin "${Java_JAVAC_EXECUTABLE}" DIRECTORY)
find_program(FUNNY_JVM_JAVAP javap HINTS "${jdk_bin}" REQUIRED)
foreach(suite IN ITEMS core arrays course_core course_arrays)
  add_test(NAME "funnyjvm_${suite}"
    COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/test/test_jvm.py"
            "${launcher}" "${FUNNY_JVM_JAVAP}" "${suite}" "${FUNNY_JVM_RUNTIME_CLASSPATH}")
  set_tests_properties("funnyjvm_${suite}" PROPERTIES SKIP_RETURN_CODE 77)
endforeach()
