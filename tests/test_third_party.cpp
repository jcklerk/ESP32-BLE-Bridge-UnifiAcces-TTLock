#include "ThirdPartyProtocol.h"
#include <cassert>
#include <vector>
using namespace ThirdPartyProtocol;
int main() {
  const uint8_t mac[]{1,2,3,4,5,6};
  const uint8_t adv[]{6,1,1,1,2,3,4,5,6};
  assert(matchesPairingAdvertisement(adv, sizeof(adv), mac));
  assert(!matchesPairingAdvertisement(adv, sizeof(adv)-1, mac));
  const uint8_t finished[]{6,1,2,1,2,3,4,5,6};
  assert(!matchesPairingAdvertisement(finished, sizeof(finished), mac));
  const uint8_t other[]{6,5,4,3,2,1};
  assert(!matchesPairingAdvertisement(adv, sizeof(adv), other));
  assert((identityPayload(Operation::Pair, mac) == std::vector<uint8_t>{1,1,2,3,4,5,6}));
  assert(identityPayload(Operation::Open, mac).empty());
  assert((controlPayload(Operation::Open, 0xffffffff, 2) == std::vector<uint8_t>{3,0,0,0,1}));
  assert(controlPayload(Operation::Pair, 0, 0).empty());
  auto wire = frame(std::vector<uint8_t>(16, 0));
  const std::vector<uint8_t> documentedCipher{0xc1,0x8c,0x99,0x21,0x8d,0x99,0x12,0xcb,
                                               0x9d,0x36,0xce,0x65,0x96,0x78,0xd9,0x5c};
  const std::vector<uint8_t> documentedFrame{0x7f,0x5a,0x05,0x03,0,0,1,0,1,0x88,0xb0,0x10,
      0xc1,0x8c,0x99,0x21,0x8d,0x99,0x12,0xcb,0x9d,0x36,0xce,0x65,0x96,0x78,0xd9,0x5c,
      0xdc,0x0d,0x0a};
  assert(frame(documentedCipher) == documentedFrame);
  assert(wire.size() == 31 && wire[9] == 0x88 && wire[10] == 0xb0 && wire[11] == 16);
  assert(wire[29] == 0x0d && wire[30] == 0x0a);
  assert(frame(std::vector<uint8_t>(17, 0)).empty());
  uint8_t battery = 0, key[16]{}; uint32_t token = 0, challenge = 0;
  std::vector<uint8_t> pairing{0x88,1,90,0,0x12,0x34,0x56,0x78};
  pairing.insert(pairing.end(), 16, 0xab);
  assert(parsePairResponse(pairing, battery, token, key));
  assert(battery == 90 && token == 0x12345678 && key[15] == 0xab);
  pairing[3] = 1;
  assert(!parsePairResponse(pairing, battery, token, key));
  assert(parseChallengeResponse({0x88,2,80,0,0,0,4}, battery, challenge));
  assert(challenge == 4 && battery == 80);
  assert(!parseChallengeResponse({0x88,2,80,0}, battery, challenge));
  uint8_t result = 0;
  assert(parseOperationResponse({0x88,3,70,0}, Operation::Open, battery, result));
  assert(!parseOperationResponse({0x88,4,70,0}, Operation::Open, battery, result));
  assert(!parseOperationResponse({0x88,5,70,0}, Operation::Status, battery, result));
}
