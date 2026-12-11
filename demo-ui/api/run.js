const DEFAULT_ENDPOINT_URL =
  "https://nachaetbang-drawer-110edc.agent.be-myagent.ai/agent/v1/run";

function parseRequestBody(req) {
  if (!req.body) return {};
  if (typeof req.body === "string") {
    try {
      return JSON.parse(req.body);
    } catch {
      return {};
    }
  }
  return req.body;
}

function extractAnswerText(respText) {
  try {
    const respObj = JSON.parse(respText);
    const firstOut =
      respObj &&
      Array.isArray(respObj.outputs) &&
      respObj.outputs[0] &&
      Array.isArray(respObj.outputs[0].outputs)
        ? respObj.outputs[0].outputs[0]
        : null;

    if (firstOut && firstOut.results && firstOut.results.message && firstOut.results.message.text) {
      return String(firstOut.results.message.text);
    }
    if (
      firstOut &&
      Array.isArray(firstOut.messages) &&
      firstOut.messages[0] &&
      firstOut.messages[0].message
    ) {
      return String(firstOut.messages[0].message);
    }
    if (respObj && respObj.detail) {
      return typeof respObj.detail === "string"
        ? respObj.detail
        : JSON.stringify(respObj.detail);
    }
    return respText;
  } catch {
    return respText;
  }
}

module.exports = async function handler(req, res) {
  if (req.method !== "POST") {
    res.status(405).json({ ok: false, status_code: 405, error: "Method Not Allowed" });
    return;
  }

  const apiKey = (process.env.AGENTBUILDER_API_KEY || "").trim();
  const endpointUrl = (process.env.AGENTBUILDER_ENDPOINT_URL || DEFAULT_ENDPOINT_URL).trim();

  if (!apiKey) {
    res.status(500).json({
      ok: false,
      status_code: 500,
      endpoint: endpointUrl,
      error: "Vercel 환경변수 AGENTBUILDER_API_KEY가 설정되어 있지 않습니다.",
    });
    return;
  }

  const parsed = parseRequestBody(req);
  const inputValue = typeof parsed.input_value === "string" ? parsed.input_value : "";
  if (!inputValue.trim()) {
    res.status(400).json({
      ok: false,
      status_code: 400,
      endpoint: endpointUrl,
      error: "input_value가 비어 있습니다.",
    });
    return;
  }

  const payload = {
    input_value: inputValue,
    input_type: "chat",
    output_type: "chat",
  };
  if (typeof parsed.session_id === "string" && parsed.session_id.trim()) {
    payload.session_id = parsed.session_id.trim();
  }

  const startMs = Date.now();
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 240000);

  try {
    const upstream = await fetch(endpointUrl, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "x-api-key": apiKey,
      },
      body: JSON.stringify(payload),
      signal: controller.signal,
    });

    const respText = await upstream.text();
    const elapsedMs = Date.now() - startMs;
    const statusCode = upstream.status;
    const answer = extractAnswerText(respText);

    res.status(200).json({
      ok: statusCode >= 200 && statusCode < 300,
      status_code: statusCode,
      elapsed_ms: elapsedMs,
      endpoint: endpointUrl,
      text: answer,
    });
  } catch (err) {
    const elapsedMs = Date.now() - startMs;
    const isAbort = err && err.name === "AbortError";
    res.status(502).json({
      ok: false,
      status_code: isAbort ? 504 : 502,
      elapsed_ms: elapsedMs,
      endpoint: endpointUrl,
      error: isAbort
        ? "운영 엔드포인트 응답 시간(240초)을 초과했습니다."
        : err && err.message
          ? err.message
          : "운영 엔드포인트 호출 중 오류가 발생했습니다.",
    });
  } finally {
    clearTimeout(timeoutId);
  }
};
