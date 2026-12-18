cmake_minimum_required(VERSION 3.16)
project(tuxos-kpmcore-inventory LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)

find_package(Qt6 REQUIRED COMPONENTS Core)
find_package(KPMcore 3.2 REQUIRED)

add_executable(tuxos-kpmcore-inventory kpmcore-inventory.cpp)
target_link_libraries(tuxos-kpmcore-inventory PRIVATE Qt6::Core kpmcore)
install(TARGETS tuxos-kpmcore-inventory RUNTIME DESTINATION libexec/tuxos)
