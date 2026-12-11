const fs = require("fs");
const path = require("path");

let cachedSample = null;

function loadSampleText() {
  if (cachedSample !== null) return cachedSample;

  const candidates = [
    path.join(__dirname, "_sample_nachaetbang.txt"),
    path.join(process.cwd(), "api", "_sample_nachaetbang.txt"),
    path.join(process.cwd(), "..", "sample_nachaetbang.txt"),
    path.join(process.cwd(), "sample_nachaetbang.txt"),
  ];

  for (const filePath of candidates) {
    if (fs.existsSync(filePath)) {
      cachedSample = fs.readFileSync(filePath, "utf8");
      return cachedSample;
    }
  }
  return null;
}

module.exports = function handler(req, res) {
  if (req.method !== "GET") {
    res.status(405).json({ ok: false, error: "Method Not Allowed" });
    return;
  }

  const content = loadSampleText();
  if (!content) {
    res.status(404).json({ ok: false, error: "sample_nachaetbang.txt not found" });
    return;
  }

  res.status(200).json({
    ok: true,
    filename: "sample_nachaetbang.txt",
    content,
  });
};
