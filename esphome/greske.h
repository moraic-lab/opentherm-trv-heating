#pragma once
// Kodovi smetnji Vitodens 100-W B1KA (servisne upute 5516536, str. 55–58).
// Kotao preko OpenTherma (ID5, OEM kod) šalje isti kod koji piše na displeju, u hex obliku (F4 = 244).
#include <string>
#include <cstdio>

inline std::string opis_greske(int k) {
  const char *t;
  switch (k) {
    case 0x10: t = "kratki spoj vanjskog senzora (kotao radi dalje)"; break;
    case 0x18: t = "prekid vanjskog senzora (kotao radi dalje)"; break;
    case 0x30: t = "kratki spoj senzora kotla (plamenik blokiran)"; break;
    case 0x38: t = "prekid senzora kotla (plamenik blokiran)"; break;
    case 0x50: t = "kratki spoj senzora spremnika (nema tople vode)"; break;
    case 0x51: t = "kratki spoj senzora istjecanja (nema tople vode)"; break;
    case 0x52: t = "kratki spoj senzora protoka (plamenik blokiran)"; break;
    case 0x58: t = "prekid senzora spremnika (nema tople vode)"; break;
    case 0x59: t = "prekid senzora istjecanja (nema tople vode)"; break;
    case 0x5A: t = "prekid senzora protoka (plamenik blokiran)"; break;
    case 0xA9: t = "greška OpenTherm komunikacije"; break;
    case 0xB0: t = "kratki spoj senzora dimnih plinova (plamenik blokiran)"; break;
    case 0xB8: t = "prekid senzora dimnih plinova (plamenik blokiran)"; break;
    case 0xE3: t = "greška u sigurnosnom nizu – graničnik (str. 64)"; break;
    case 0xE5: t = "unutarnja greška – ionizacijska elektroda (RESET na kotlu)"; break;
    case 0xF0: t = "unutarnja greška – zamijeniti regulaciju"; break;
    case 0xF1: t = "previsoka temp. dimnih plinova – tlak vode, pumpa, zrak (RESET)"; break;
    case 0xF2: t = "aktivirao se graničnik temperature – tlak vode, pumpa (RESET)"; break;
    case 0xF3: t = "signal plamena već pri startu – ionizacijska el. (RESET)"; break;
    case 0xF4: t = "nema signala plamena – plin, elektrode, paljenje (RESET)"; break;
    case 0xF8: t = "plinski ventil zatvara sa zakašnjenjem (RESET)"; break;
    case 0xF9: t = "prenizak broj okretaja ventilatora pri startu (RESET)"; break;
    case 0xFA: t = "ventilator se ne zaustavlja (RESET)"; break;
    case 0xFC: t = "kvar upravljanja ventilatorom (plamenik blokiran)"; break;
    case 0xFD:
    case 0xFF: t = "greška automata paljenja – elektrode, EMC (RESET)"; break;
    case 0x00: t = "greška bez koda"; break;
    default:   t = "nepoznat kod (vidi upute str. 55–58)"; break;
  }
  char b[112];
  snprintf(b, sizeof(b), "%02X – %s", k, t);
  return std::string(b);
}
