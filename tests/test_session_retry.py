import subprocess
import tempfile
from pathlib import Path
work = tempfile.TemporaryDirectory()
test_source = str(Path(work.name) / "test.cpp")
test_binary = str(Path(work.name) / "test")
s=(Path(__file__).resolve().parents[1] / 'src/TTLockClient.cpp').read_text();a=s.index('    auto runTransaction');b=s.index('    bool batteryDue',a);block=s[a:b]
pre=r'''
#include <vector>
#include <string>
#include <cstdint>
#include <ctime>
#include <cassert>
#include <iostream>
using String=std::string;
struct Logger {template<class...T>void printf(const char*,T...){};}Serial;
namespace AppConfig{}
uint32_t millis(){return 0;}void delay(int){}
void timing(const char*){}
enum class ExchangeFailure{None,Transport,Timeout,InvalidFrame,Crc,Truncated,Decrypt,Opcode};
ExchangeFailure lastExchangeFailure_;
struct Client {bool up=true;bool isConnected(){return up;}};
struct Lock {uint8_t aesKey[16]{};char unlockKey[24]{"123"};};
std::vector<uint8_t> buildCheckUserTimePayload(){return {1};}
std::vector<uint8_t> buildFrame(Lock,uint8_t,const uint8_t*,size_t){return {1};}
std::vector<uint8_t> buildUnlockPayload(uint32_t ps,const char*){return {uint8_t(ps)};}
int checks=0,unlocks=0,scenario=0;
bool exchange(void*,std::vector<uint8_t>,uint8_t*,uint8_t cmd,std::vector<uint8_t>& p,String& error){
 lastExchangeFailure_=ExchangeFailure::None;
 if(cmd==0x55){++checks;p={0x55,1,0,0,0,uint8_t(checks)};return true;}
 ++unlocks;
 if(scenario==1&&unlocks==1){p={0x47,0};return true;}
 if(scenario==2&&unlocks==1){lastExchangeFailure_=ExchangeFailure::Crc;error="CRC";return false;}
 if(scenario==3){p={0x47,0};return true;}
 if(scenario==4){lastExchangeFailure_=ExchangeFailure::Transport;error="write";return false;}
 p={0x47,1};return true;
}
bool run(int kind){scenario=kind;checks=unlocks=0;Lock lock;Client connection;Client* client=&connection;void* writeChr=nullptr;uint32_t timingMark=0;bool success=false,invalidateGattCache=false;String error;
'''
post=r'''
(void)timingMark;(void)invalidateGattCache;return success;}
int main(){assert(run(0)&&checks==1&&unlocks==1);assert(run(1)&&checks==2&&unlocks==2);assert(run(2)&&checks==2&&unlocks==2);assert(!run(3)&&checks==3&&unlocks==3);assert(!run(4)&&checks==1&&unlocks==1);std::cout<<"PASS: fast success, rejection retry, corrupt-data retry, retry limit, transport fallback\n";}
'''
Path(test_source).write_text(pre+block+post)

subprocess.run(["g++", "-std=c++17", "-Wall", "-Wextra", test_source, "-o", test_binary], check=True)
subprocess.run([test_binary], check=True)
