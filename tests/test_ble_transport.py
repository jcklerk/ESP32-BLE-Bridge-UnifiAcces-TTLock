import subprocess
import tempfile
from pathlib import Path
work = tempfile.TemporaryDirectory()
test_source = str(Path(work.name) / "test.cpp")
test_binary = str(Path(work.name) / "test")
src=(Path(__file__).resolve().parents[1] / 'src/TTLockClient.cpp').read_text()
def method(name):
 a=src.index(name); a=src.rfind('\n',0,a)+1;b=src.index('{',a);depth=1;i=b+1
 while depth:
  depth+=(src[i]=='{')-(src[i]=='}');i+=1
 return src[a:i]
pre=r'''
#include <vector>
#include <deque>
#include <string>
#include <algorithm>
#include <cstdint>
#include <cassert>
#include <iostream>
using String=std::string;
struct Sem {int n;bool mutex;};using SemaphoreHandle_t=Sem*;
constexpr int pdTRUE=1,portMAX_DELAY=-1;
uint32_t clockMs=0;
uint32_t millis(){return clockMs;}
int pdMS_TO_TICKS(uint32_t n){return n;}
int xSemaphoreTake(Sem* s,int ticks){if(s->mutex)return 1;if(s->n){--s->n;return 1;}if(ticks>0)clockMs+=ticks;return 0;}
void xSemaphoreGive(Sem* s){if(!s->mutex)++s->n;}
void logProtocolEvent(const char*,uint8_t,size_t,const char* =nullptr){}
namespace AppConfig{constexpr uint32_t BLE_RESPONSE_TIMEOUT_MS=50;}
class TTLockClient;
struct NimBLERemoteCharacteristic {TTLockClient* owner;std::vector<uint8_t> delivery;bool fail=false;bool writeValue(uint8_t*,size_t,bool);};
class TTLockClient {
public:
 enum class ExchangeFailure{None,Transport,Timeout,InvalidFrame,Crc,Truncated,Decrypt,Opcode};
 ExchangeFailure lastExchangeFailure_=ExchangeFailure::None;
 Sem semaphore{0,false},mutex{0,true};Sem* responseSem_=&semaphore;Sem* rxMutex_=&mutex;
 std::vector<uint8_t> rxBuffer_;std::deque<std::vector<uint8_t>> responseQueue_;
 void onNotify(const uint8_t*,size_t);void clearResponses();
 bool exchange(NimBLERemoteCharacteristic*,const std::vector<uint8_t>&,const uint8_t[16],uint8_t,std::vector<uint8_t>&,String&,uint32_t=0);
 static uint8_t crc8Maxim(const uint8_t*,size_t);
 static bool aesCbcDecrypt(const uint8_t*,const uint8_t* p,size_t n,std::vector<uint8_t>& out){if(n&&p[0]==0xff)return false;out.assign(p,p+n);return true;}
};
bool NimBLERemoteCharacteristic::writeValue(uint8_t*,size_t,bool){if(fail)return false;if(!delivery.empty()){auto d=delivery;delivery.clear();owner->onNotify(d.data(),d.size());}return true;}
std::vector<uint8_t> frame(std::vector<uint8_t> data){std::vector<uint8_t> f(12);f[0]=0x7f;f[1]=0x5a;f[11]=data.size();f.insert(f.end(),data.begin(),data.end());f.push_back(TTLockClient::crc8Maxim(f.data(),f.size()));return f;}
'''
body='\n'.join(method(n) for n in ['void TTLockClient::onNotify','void TTLockClient::clearResponses','bool TTLockClient::exchange','uint8_t TTLockClient::crc8Maxim'])
main=r'''
int main(){
 TTLockClient c;auto a=frame({0x47,1,0x0d,0x0a});auto b=frame({0x14,1,75});
 c.onNotify(a.data(),5);assert(c.responseQueue_.empty());c.onNotify(a.data()+5,a.size()-5);assert(c.responseQueue_.front()==a);
 c.clearResponses();auto combined=a;combined.insert(combined.end(),b.begin(),b.end());c.onNotify(combined.data(),combined.size());assert(c.responseQueue_.size()==2);
 c.clearResponses();NimBLERemoteCharacteristic chr{&c,combined};std::vector<uint8_t> out;String error;uint8_t key[16]{};
 assert(c.exchange(&chr,{1},key,0x14,out,error));assert(out[2]==75);
 a.back()^=1;chr.delivery=a;assert(!c.exchange(&chr,{1},key,0x47,out,error));assert(c.lastExchangeFailure_==TTLockClient::ExchangeFailure::Crc);
 chr.delivery=frame({0xff,1});assert(!c.exchange(&chr,{1},key,0x47,out,error));assert(c.lastExchangeFailure_==TTLockClient::ExchangeFailure::Decrypt);
 chr.delivery=frame({0x14,1});clockMs=0;assert(!c.exchange(&chr,{1},key,0x47,out,error,20));assert(clockMs==20);
 chr.fail=true;assert(!c.exchange(&chr,{1},key,0x47,out,error));assert(c.lastExchangeFailure_==TTLockClient::ExchangeFailure::Transport);
 c.clearResponses();combined.clear();for(int i=0;i<12;++i){auto f=frame({0x47,1});combined.insert(combined.end(),f.begin(),f.end());}c.onNotify(combined.data(),combined.size());assert(c.responseQueue_.size()==8);assert(c.rxBuffer_.empty());
 std::cout<<"PASS: fragmented/coalesced frames, binary CRLF, push filtering, CRC, decrypt, deadline, transport, bounded queue\n";
}
'''
Path(test_source).write_text(pre+body+main)

subprocess.run(["g++", "-std=c++17", "-Wall", "-Wextra", test_source, "-o", test_binary], check=True)
subprocess.run([test_binary], check=True)
