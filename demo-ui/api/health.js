const DEFAULT_ENDPOINT_URL =
  "https://nachaetbang-drawer-110edc.agent.be-myagent.ai/agent/v1/run";

module.exports = function handler(req, res) {
  if (req.method !== "GET") {
    res.status(405).json({ ok: false, error: "Method Not Allowed" });
    return;
  }

  const endpoint = process.env.AGENTBUILDER_ENDPOINT_URL || DEFAULT_ENDPOINT_URL;
  const hasApiKey = Boolean(
    process.env.AGENTBUILDER_API_KEY && process.env.AGENTBUILDER_API_KEY.trim()
  );

  res.status(200).json({
    ok: true,
    endpoint,
    has_api_key: hasApiKey,
    runtime: "vercel",
  });
};
