#pragma once

#include <cstddef>
#include <cstdint>
#include <vector>

// Wire-format helpers for Sciener's third-party-device example. This codec is
// deliberately separate from the working V3 application-command transport.
namespace ThirdPartyProtocol {
constexpr uint8_t kCommand = 0x88;
enum class Operation : uint8_t { Pair = 1, Challenge = 2, Open = 3, Close = 4, Status = 5 };

std::vector<uint8_t> identityPayload(Operation operation, const uint8_t mac[6]);
std::vector<uint8_t> controlPayload(Operation operation, uint32_t permanentToken, uint32_t challenge);
std::vector<uint8_t> statusPayload();
bool matchesPairingAdvertisement(const uint8_t* data, size_t length, const uint8_t lockAddress[6]);
// Wrap already-encrypted, PKCS#7-padded AES-CBC ciphertext; IV is the key in
// the vendor example. Encryption and credentials are owned by the caller.
std::vector<uint8_t> frame(const std::vector<uint8_t>& ciphertext);
bool parsePairResponse(const std::vector<uint8_t>& plain, uint8_t& battery,
                       uint32_t& token, uint8_t key[16]);
bool parseChallengeResponse(const std::vector<uint8_t>& plain, uint8_t& battery,
                            uint32_t& challenge);
bool parseOperationResponse(const std::vector<uint8_t>& plain, Operation operation,
                            uint8_t& battery, uint8_t& result);
}
