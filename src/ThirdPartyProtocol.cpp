#include "ThirdPartyProtocol.h"

namespace ThirdPartyProtocol {
namespace {
uint32_t be32(const uint8_t* p) {
  return (uint32_t(p[0]) << 24) | (uint32_t(p[1]) << 16) | (uint32_t(p[2]) << 8) | p[3];
}
uint8_t crc8(const uint8_t* data, size_t size) {
  uint8_t crc = 0;
  for (size_t i = 0; i < size; ++i) {
    uint8_t value = data[i];
    for (unsigned bit = 0; bit < 8; ++bit) {
      const bool mix = (crc ^ value) & 1;
      crc >>= 1;
      if (mix) crc ^= 0x8c;
      value >>= 1;
    }
  }
  return crc;
}
bool header(const std::vector<uint8_t>& p, Operation op, size_t size) {
  return p.size() == size && p[0] == kCommand && p[1] == static_cast<uint8_t>(op);
}
}

std::vector<uint8_t> identityPayload(Operation op, const uint8_t mac[6]) {
  if ((op != Operation::Pair && op != Operation::Challenge) || !mac) return {};
  std::vector<uint8_t> p{static_cast<uint8_t>(op)};
  p.insert(p.end(), mac, mac + 6);
  return p;
}

std::vector<uint8_t> controlPayload(Operation op, uint32_t token, uint32_t challenge) {
  if (op != Operation::Open && op != Operation::Close) return {};
  const uint32_t sum = token + challenge; // Defined modulo 2^32.
  return {static_cast<uint8_t>(op), uint8_t(sum >> 24), uint8_t(sum >> 16),
          uint8_t(sum >> 8), uint8_t(sum)};
}

std::vector<uint8_t> statusPayload() { return {static_cast<uint8_t>(Operation::Status)}; }

bool matchesPairingAdvertisement(const uint8_t* data, size_t length, const uint8_t lockAddress[6]) {
  if (!data || !lockAddress || length < 9 || data[0] != 0x06 || data[1] != 0x01 || data[2] != 0x01) return false;
  for (size_t i = 0; i < 6; ++i) if (data[3 + i] != lockAddress[i]) return false;
  return true;
}

std::vector<uint8_t> frame(const std::vector<uint8_t>& ciphertext) {
  if (ciphertext.empty() || ciphertext.size() > 240 || ciphertext.size() % 16) return {};
  std::vector<uint8_t> out{0x7f, 0x5a, 0x05, 0x03, 0, 0, 1, 0, 1,
                           kCommand, 0xb0, static_cast<uint8_t>(ciphertext.size())};
  out.insert(out.end(), ciphertext.begin(), ciphertext.end());
  out.push_back(crc8(out.data(), out.size()));
  out.push_back(0x0d); out.push_back(0x0a);
  return out;
}

bool parsePairResponse(const std::vector<uint8_t>& p, uint8_t& battery,
                       uint32_t& token, uint8_t key[16]) {
  if (!key || !header(p, Operation::Pair, 24) || p[3] != 0 || p[2] > 100) return false;
  battery = p[2]; token = be32(&p[4]);
  for (size_t i = 0; i < 16; ++i) key[i] = p[8 + i];
  return true;
}
bool parseChallengeResponse(const std::vector<uint8_t>& p, uint8_t& battery,
                            uint32_t& challenge) {
  if (!header(p, Operation::Challenge, 7) || p[2] > 100) return false;
  battery = p[2]; challenge = be32(&p[3]);
  return true;
}
bool parseOperationResponse(const std::vector<uint8_t>& p, Operation op,
                            uint8_t& battery, uint8_t& result) {
  if ((op != Operation::Open && op != Operation::Close) ||
      !header(p, op, 4) || p[2] > 100) return false;
  battery = p[2]; result = p[3];
  return true;
}
}
