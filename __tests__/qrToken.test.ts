import { extractQrToken } from "@/lib/qrToken";
import { detectPlateCountry, getLicensePlateError } from "@/lib/licensePlate";

const TOKEN = "AbCdEfGhIjKlMnOpQrStUvWxYz0123456789_-abcd"; // 42 url-safe chars

describe("extractQrToken", () => {
  it("reads our sticker URLs", () => {
    expect(extractQrToken(`https://vizinhoalert.eu/vehicle/${TOKEN}`)).toBe(TOKEN);
    expect(extractQrToken(`https://www.vizinhoalert.eu/vehicle/${TOKEN}/`)).toBe(TOKEN);
    expect(extractQrToken(`https://vizinhoalert.eu/vehicle/${TOKEN}?ref=sticker`)).toBe(TOKEN);
  });

  it("still reads the first stickers (printed with the server address)", () => {
    expect(extractQrToken(`http://46.224.205.82:8000/vehicle/${TOKEN}`)).toBe(TOKEN);
  });

  it("accepts a bare token", () => {
    expect(extractQrToken(TOKEN)).toBe(TOKEN);
  });

  it("rejects other sites and other QR codes", () => {
    expect(extractQrToken(`https://evil.example/vehicle/${TOKEN}`)).toBeNull();
    expect(extractQrToken(`http://vizinhoalert.eu/vehicle/${TOKEN}`)).toBeNull();
    expect(extractQrToken("WIFI:S:home;T:WPA;P:secret;;")).toBeNull();
    expect(extractQrToken("https://vizinhoalert.eu/vehicle/short")).toBeNull();
  });
});

describe("license plates", () => {
  it("matches the API's country order", () => {
    expect(detectPlateCountry("12-AA-34")?.countryCode).toBe("PT");
    expect(detectPlateCountry("AB12CDE")?.countryCode).toBe("GB");
    expect(detectPlateCountry("12D12345")?.countryCode).toBe("IE");
  });

  it("rejects words that only looked like Polish plates", () => {
    expect(getLicensePlateError("INVALID")).not.toBeNull();
  });
});
