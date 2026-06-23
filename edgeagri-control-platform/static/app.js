const $ = (id) => document.getElementById(id);

const appState = {
  latest: null,
  history: [],
  events: [],
  timer: null,
  captcha: "",
  loginFailCount: 0,
  camUrl: localStorage.getItem("edgeagriCamUrl") || "http://192.168.4.42:81/stream",
};

function toast(message) {
  const el = $("toast");
  el.textContent = message;
  el.classList.add("show");
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => el.classList.remove("show"), 2800);
}

function fmt(value, digits = 1) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "--";
  return Number(value).toFixed(digits).replace(/\.0$/, "");
}

function text(id, value) {
  const el = $(id);
  if (el) el.textContent = value;
}

function randomCaptcha() {
  const chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
  let code = "";
  for (let i = 0; i < 4; i += 1) {
    code += chars[Math.floor(Math.random() * chars.length)];
  }
  appState.captcha = code;
  text("captchaCode", code);
  $("captchaInput").value = "";
}

function showLoginMessage(message) {
  text("loginMessage", message);
}

function checkLogin() {
  const username = $("username").value.trim();
  const password = $("password").value;
  const captcha = $("captchaInput").value.trim().toUpperCase();

  if (!username) {
    showLoginMessage("请输入用户名");
    return;
  }

  if (password !== "123456") {
    appState.loginFailCount += 1;
    showLoginMessage("密码错误，请重试");
    updateSecurityTip();
    return;
  }

  if (captcha !== appState.captcha) {
    appState.loginFailCount += 1;
    showLoginMessage("验证码错误，请刷新后重试");
    randomCaptcha();
    updateSecurityTip();
    return;
  }

  appState.loginFailCount = 0;
  updateSecurityTip();
  showLoginMessage("");
  enterPlatform();
}

function updateSecurityTip() {
  const tip = $("securityTip");
  if (!tip) return;
  if (appState.loginFailCount >= 3) {
    tip.classList.remove("hidden");
  } else {
    tip.classList.add("hidden");
  }
}

function togglePassword() {
  const input = $("password");
  const button = $("togglePassword");
  if (input.type === "password") {
    input.type = "text";
    button.textContent = "隐藏";
  } else {
    input.type = "password";
    button.textContent = "显示";
  }
}

async function api(path, options = {}) {
  const res = await fetch(path, {
    cache: "no-store",
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
  });
  const type = res.headers.get("Content-Type") || "";
  const data = type.includes("application/json") ? await res.json() : await res.text();
  if (!res.ok) throw new Error(data.message || data.error || res.statusText);
  return data;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function shortPath(path) {
  if (!path) return "--";
  return String(path).split(/[\\/]/).pop();
}

const TOMATO_DISEASE_INFO = {
  "tomato bacterial spot": {
    name: "番茄细菌性斑点病",
    intro: "主要由细菌侵染引起，叶片和果实上会出现小型水渍状斑点，后期斑点变褐、坏死，潮湿环境下更容易扩散。",
    treatment: "减少叶面喷水，增强通风，及时摘除重病叶；避免带水操作，可使用铜制剂或登记允许的细菌性病害药剂进行防治。"
  },
  "tomato early blight": {
    name: "番茄早疫病",
    intro: "常见于番茄中后期，叶片会出现褐色同心轮纹病斑，严重时叶片干枯脱落，容易在高湿和通风差的环境中加重。",
    treatment: "清理病叶并带离种植区，降低叶面湿度，避免过密种植；可轮换使用代森锰锌、百菌清或嘧菌酯类药剂，按说明安全施用。"
  },
  "tomato late blight": {
    name: "番茄晚疫病",
    intro: "晚疫病发展快，叶片常出现暗绿色至褐色水浸状病斑，潮湿时病斑边缘可能出现霉层，严重时整株快速萎蔫。",
    treatment: "发现后优先隔离病株，降低湿度并加强通风，避免浇水溅到叶片；可选用霜霉威、烯酰吗啉等针对卵菌病害的药剂防治。"
  },
  "tomato leaf mold": {
    name: "番茄叶霉病",
    intro: "叶霉病多发生在温室和高湿环境，叶面出现淡黄色斑块，叶背常有灰褐色霉层，湿度越高扩展越明显。",
    treatment: "控制空气湿度，及时通风排湿，摘除下部病叶；发病初期可使用保护性杀菌剂或三唑类药剂轮换处理。"
  },
  "tomato septoria leaf spot": {
    name: "番茄斑枯病",
    intro: "叶片上常出现许多圆形小斑点，中心灰白、边缘深褐，严重时叶片黄化并提前脱落，影响光合作用。",
    treatment: "摘除病叶并清理残体，减少叶面长时间潮湿；保持株距和通风，可使用保护性杀菌剂进行早期预防。"
  },
  "tomato spider mites two-spotted spider mite": {
    name: "番茄二斑叶螨",
    intro: "属于虫害，常在叶背吸食汁液，叶片出现黄白小点、失绿，严重时可见细网并导致叶片干枯。",
    treatment: "重点检查叶背，少量时可冲洗或摘除重害叶；严重时使用阿维菌素、乙螨唑等杀螨剂轮换，避免长期单一用药。"
  },
  "tomato target spot": {
    name: "番茄靶斑病",
    intro: "病斑多呈圆形或近圆形，常有类似靶心的环纹，湿热环境下更容易发生，叶片、茎和果实都可能受害。",
    treatment: "清除病残体，降低田间湿度，避免叶面长期积水；发病初期可用广谱保护性杀菌剂并配合通风管理。"
  },
  "tomato yellow leaf curl virus": {
    name: "番茄黄化曲叶病毒病",
    intro: "由病毒引起，常表现为叶片变小、发黄、卷曲，植株矮化，通常与烟粉虱等传毒昆虫有关。",
    treatment: "病毒病无法直接治愈，重点是拔除重病株、控制烟粉虱、使用防虫网和黄板；育苗和移栽时优先选择健康苗。"
  },
  "tomato healthy": {
    name: "番茄健康叶片",
    intro: "当前识别结果倾向于健康或未见明显病虫害特征，叶片颜色和纹理没有明显异常。",
    treatment: "继续保持正常巡检，注意通风、光照和水肥平衡；若环境湿度偏高，仍建议适当通风预防真菌病害。"
  },
  "tomato mosaic virus": {
    name: "番茄花叶病毒病",
    intro: "常表现为叶片深浅绿相间、皱缩或畸形，植株长势变弱，可能通过接触、工具或病残体传播。",
    treatment: "及时隔离疑似病株，工具消毒，减少人为传播；病毒病无特效治疗，应加强预防并清除病残体。"
  }
};

function normalizeDiseaseKey(value) {
  return String(value || "")
    .toLowerCase()
    .replaceAll("_", " ")
    .replaceAll("-", " ")
    .replace(/\s+/g, " ")
    .trim();
}

function diseaseInfoFor(value) {
  const raw = String(value || "").trim();
  const normalized = normalizeDiseaseKey(raw);
  if (!raw || raw.includes("未检测") || raw.includes("等待")) {
    return {
      name: raw || "等待识别",
      intro: "暂未检测到明确病虫害目标。若画面来自手机屏幕，请尽量调高亮度、减少反光，并让叶片占满画面。",
      treatment: "保持巡检，必要时重新对焦或换用更清晰的叶片图片；结合温湿度、通风和土壤湿度判断是否存在环境风险。"
    };
  }
  if (TOMATO_DISEASE_INFO[normalized]) return TOMATO_DISEASE_INFO[normalized];
  const foundKey = Object.keys(TOMATO_DISEASE_INFO).find((key) => normalized.includes(key) || key.includes(normalized));
  return foundKey ? TOMATO_DISEASE_INFO[foundKey] : {
    name: raw,
    intro: "该类别尚未配置详细中文说明，建议人工复核叶片正反面和环境条件。",
    treatment: "先隔离疑似异常叶片，记录识别时间、图片和环境数据，再根据具体症状选择防治措施。"
  };
}

function displayDiseaseName(value) {
  return diseaseInfoFor(value).name;
}

function drawRisk(score) {
  const canvas = $("riskCanvas");
  const ctx = canvas.getContext("2d");
  const risk = Math.max(0, Math.min(Number(score || 0), 100));
  ctx.clearRect(0, 0, canvas.width, canvas.height);

  ctx.lineWidth = 14;
  ctx.strokeStyle = "rgba(255,255,255,.08)";
  ctx.beginPath();
  ctx.arc(90, 90, 68, 0, Math.PI * 2);
  ctx.stroke();

  const color = risk >= 70 ? "#FB7185" : risk >= 40 ? "#0EA5E9" : "#2DD4BF";
  ctx.strokeStyle = color;
  ctx.shadowColor = color;
  ctx.shadowBlur = 16;
  ctx.beginPath();
  ctx.arc(90, 90, 68, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * risk / 100);
  ctx.stroke();
  ctx.shadowBlur = 0;
}

function drawGauge(id, value, max, color, unit) {
  const canvas = $(id);
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  const width = canvas.width;
  const height = canvas.height;
  const cx = width / 2;
  const cy = height - 16;
  const radius = 55;
  const safeValue = Math.max(0, Math.min(Number(value || 0), max));
  const ratio = max > 0 ? safeValue / max : 0;
  const start = Math.PI * 1.08;
  const end = Math.PI * 1.92;
  const angle = start + (end - start) * ratio;

  ctx.clearRect(0, 0, width, height);
  ctx.lineCap = "round";

  ctx.strokeStyle = "rgba(148,163,184,.16)";
  ctx.lineWidth = 10;
  ctx.beginPath();
  ctx.arc(cx, cy, radius, start, end);
  ctx.stroke();

  ctx.strokeStyle = color;
  ctx.shadowColor = color;
  ctx.shadowBlur = 14;
  ctx.beginPath();
  ctx.arc(cx, cy, radius, start, angle);
  ctx.stroke();
  ctx.shadowBlur = 0;

  const needle = radius - 12;
  ctx.strokeStyle = "rgba(248,250,252,.92)";
  ctx.lineWidth = 2.4;
  ctx.beginPath();
  ctx.moveTo(cx, cy);
  ctx.lineTo(cx + Math.cos(angle) * needle, cy + Math.sin(angle) * needle);
  ctx.stroke();

  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.arc(cx, cy, 4.5, 0, Math.PI * 2);
  ctx.fill();

  ctx.fillStyle = "rgba(248,250,252,.84)";
  ctx.font = "700 13px Microsoft YaHei";
  ctx.textAlign = "center";
  ctx.fillText(value === null || value === undefined ? `--${unit}` : `${fmt(safeValue, unit === "ADC" ? 0 : 1)}${unit}`, cx, 22);
}

function setBar(id, value, max, label) {
  const bar = $(id);
  if (!bar) return;
  const ratio = Math.max(0, Math.min(Number(value || 0) / max, 1));
  bar.style.setProperty("--w", `${ratio * 100}%`);
  text(`${id}Val`, label);
}

function rainTextFromPercent(percent, status) {
  const value = Number(percent || 0);
  if (status === 1 && value >= 85) return "无雨/AO待校准";
  if (status === 0 || value >= 70) return "大雨/大量水滴";
  if (value >= 40) return "中雨/明显湿润";
  if (value >= 10) return "小雨/轻微水滴";
  return "无雨";
}

function setCameraStream(url) {
  const input = $("esp32CamUrl");
  const img = $("esp32CamStream");
  const placeholder = $("camPlaceholder");
  const status = $("camStatus");
  if (!input || !img) return;

  const normalizedUrl = normalizeCameraUrl(url);
  input.value = normalizedUrl || "";
  img.onerror = () => {
    img.classList.remove("active");
    placeholder?.classList.remove("hidden");
    const hint = $("camPlaceholder")?.querySelector("span");
    if (hint) hint.textContent = "视频流不可达，请检查 ESP32-CAM IP 或端口";
    text("camStatus", "视频不可达");
  };

  if (!normalizedUrl) {
    img.removeAttribute("src");
    img.classList.remove("active");
    placeholder?.classList.remove("hidden");
    text("camStatus", "等待接入");
    return;
  }

  img.src = normalizedUrl;
  img.classList.add("active");
  placeholder?.classList.add("hidden");
  text("camStatus", "视频接入中");
}

function normalizeCameraUrl(url) {
  const raw = String(url || "").trim();
  if (!raw) return "";

  try {
    const parsed = new URL(raw);
    if (!parsed.pathname || parsed.pathname === "/") {
      parsed.port = "81";
      parsed.pathname = "/stream";
      parsed.search = "";
      parsed.hash = "";
    }
    return parsed.toString();
  } catch (error) {
    return raw;
  }
}

function saveCameraUrl() {
  const url = normalizeCameraUrl($("esp32CamUrl").value);
  appState.camUrl = url;
  localStorage.setItem("edgeagriCamUrl", url);
  setCameraStream(url);
  toast(url ? "ESP32-CAM监控地址已接入" : "已清空监控地址");
}

function drawLineChart(canvas, rows, series) {
  const ctx = canvas.getContext("2d");
  const width = canvas.width;
  const height = canvas.height;
  const pad = { left: 48, right: 20, top: 28, bottom: 42 };
  ctx.clearRect(0, 0, width, height);

  ctx.fillStyle = "rgba(26,36,36,.20)";
  ctx.fillRect(0, 0, width, height);

  const values = [];
  for (const row of rows) {
    for (const s of series) {
      const value = Number(row[s.key]);
      if (!Number.isNaN(value)) values.push(value);
    }
  }
  const min = values.length ? Math.min(...values) : 0;
  const max = values.length ? Math.max(...values) : 100;
  const span = Math.max(1, max - min);

  ctx.strokeStyle = "rgba(45,212,191,.10)";
  ctx.lineWidth = 1;
  for (let i = 0; i <= 5; i++) {
    const y = pad.top + (height - pad.top - pad.bottom) * i / 5;
    ctx.beginPath();
    ctx.moveTo(pad.left, y);
    ctx.lineTo(width - pad.right, y);
    ctx.stroke();
  }

  ctx.fillStyle = "#94A3B8";
  ctx.font = "12px Microsoft YaHei";
  ctx.fillText(fmt(max), 8, pad.top + 5);
  ctx.fillText(fmt(min), 8, height - pad.bottom + 4);

  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;
  const len = Math.max(rows.length - 1, 1);

  series.forEach((s, idx) => {
    ctx.strokeStyle = s.color;
    ctx.lineWidth = 2.3;
    ctx.shadowColor = s.color;
    ctx.shadowBlur = 8;
    ctx.beginPath();
    rows.forEach((row, i) => {
      const value = Number(row[s.key]);
      const x = pad.left + plotW * i / len;
      const y = pad.top + plotH - ((value - min) / span) * plotH;
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.stroke();
    ctx.shadowBlur = 0;

    ctx.fillStyle = s.color;
    ctx.fillRect(pad.left + idx * 118, height - 22, 18, 3);
    ctx.fillStyle = "#F8FAFC";
    ctx.fillText(s.name, pad.left + idx * 118 + 25, height - 17);
  });
}

function updateOverview(data) {
  text("temp", fmt(data.temp));
  text("humi", fmt(data.humi));
  text("soil", fmt(data.soil_percent));
  text("lightVal", fmt(data.light_value, 0));
  text("gasVal", fmt(data.gas_adc, 0));
  text("rainState", data.rain_level_text || rainTextFromPercent(data.rain_percent, data.rain_status));
  text("rainVal", `${fmt(data.rain_percent)}%`);

  drawGauge("tempGauge", data.temp, 50, "#2DD4BF", "℃");
  drawGauge("humiGauge", data.humi, 100, "#38BDF8", "%");
  drawGauge("soilGauge", data.soil_percent, 100, "#5EEAD4", "%");
  drawGauge("lightGauge", data.light_value, 1023, "#0EA5E9", "ADC");
  drawGauge("gasGauge", data.gas_adc, 1023, "#FB7185", "ADC");
  drawGauge("rainGauge", data.rain_percent || (data.rain_status === 0 ? 100 : 0), 100, "#60A5FA", "%");

  setBar("tempBar", data.temp, 50, `${fmt(data.temp)}℃`);
  setBar("humiBar", data.humi, 100, `${fmt(data.humi)}%`);
  setBar("soilBar", data.soil_percent, 100, `${fmt(data.soil_percent)}%`);
  setBar("lightBar", data.light_value, 1023, `${fmt(data.light_value, 0)} ADC`);
  setBar("gasBar", data.gas_adc, 1023, `${fmt(data.gas_adc, 0)} ADC`);

  text("networkChip", data.network_online ? "NETWORK 在线" : `断网自治 ${data.offline_duration_seconds || 0}s`);
  text("mqttChip", data.mqtt_connected ? "MQTT 已连接" : "MQTT 离线");
  text("cycle", `${fmt(data.control_cycle_ms)} ms`);

  const vision = data.vision || {};
  const riskScore = vision.risk_score ?? "--";
  const diseaseInfo = diseaseInfoFor(vision.dominant_problem);
  text("riskScore", riskScore);
  drawRisk(Number(vision.risk_score || 0));
  text("systemHeadline", vision.health_status || "边缘节点运行中");
  text("systemSubline", vision.dominant_problem ? `视觉诊断：${diseaseInfo.name}` : "低延时控制闭环由树莓派本地执行，电脑平台负责远程总控。");

  const rules = data.rules && data.rules.length ? data.rules : ["等待树莓派规则引擎输出"];
  $("rules").innerHTML = rules.map((rule) => `<div class="rule">${escapeHtml(rule)}</div>`).join("");
}

function updateDevices(data) {
  const actuators = data.actuators || {};
  const modes = data.manual_modes || {};
  const keys = ["water_pump", "light_strip", "fan", "buzzer"];
  keys.forEach((key) => {
    text(`${key}State`, actuators[key] ? "ON" : "OFF");
    text(`${key}Mode`, modes[key] || "AUTO");
  });
}

function updateVision(data) {
  const vision = data.vision || {};
  const diseaseInfo = diseaseInfoFor(vision.dominant_problem);
  text("visionStatus", vision.status || "--");
  text("dominantProblem", diseaseInfo.name || "等待识别");
  text("visionModel", shortPath(vision.model));
  text("diseaseCount", vision.disease_count ?? "--");
  text("pestCount", vision.pest_count ?? "--");
  text("inferMs", vision.inference_ms ? `${fmt(vision.inference_ms)}ms` : "--");
  text("modelPath", vision.model || "--");
  text("frameId", vision.frame_id ?? "--");
  text("riskLevel", vision.risk_level || "--");
  text("diseaseIntro", diseaseInfo.intro);
  text("diseaseTreatment", diseaseInfo.treatment);

  const suggestions = [
    ...(vision.suggestions || []),
    diseaseInfo.treatment,
  ].filter(Boolean);
  $("suggestions").innerHTML = [...new Set(suggestions.length ? suggestions : ["暂无诊断建议"])]
    .map((item) => `<div class="suggestion">${escapeHtml(item)}</div>`)
    .join("");
}

async function runLocalYoloTest() {
  const input = $("localYoloFile");
  const file = input?.files?.[0];
  if (!file) {
    toast("请先选择一张番茄叶片图片");
    return;
  }

  text("visionStatus", "local testing");
  toast("正在调用本地 YOLO 模型...");
  try {
    const res = await fetch("/api/local/yolo-detect", {
      method: "POST",
      cache: "no-store",
      headers: { "Content-Type": file.type || "image/jpeg" },
      body: await file.arrayBuffer(),
    });
    const result = await res.json();
    if (!res.ok || !result.ok) throw new Error(result.message || "本地识别失败");
    updateVision({ vision: { ...result, status: "local ok" } });
    if (result.annotated_url) {
      $("visionStream").src = `${result.annotated_url}?ts=${Date.now()}`;
    }
    toast(`本地识别完成：${displayDiseaseName(result.dominant_problem) || "--"}`);
  } catch (error) {
    text("visionStatus", "local error");
    toast(`本地识别失败：${error.message}`);
  }
}

function updateEvents(events) {
  const list = $("eventList");
  if (!events.length) {
    list.innerHTML = `<div class="event"><small>暂无事件</small><b>未检测到中高风险病虫害事件</b><span>--</span></div>`;
    return;
  }
  list.innerHTML = events.map((event) => `
    <div class="event">
      <small>${escapeHtml(event.created_at)}</small>
      <b>${escapeHtml(displayDiseaseName(event.dominant_problem || "未知异常"))}</b>
      <span>${escapeHtml(event.risk_level || "--")} / ${fmt(event.risk_score, 0)}</span>
    </div>
  `).join("");
}

function updateCharts() {
  const rows = appState.history.slice(-160);
  drawLineChart($("trendChart"), rows, [
    { key: "temp", name: "温度", color: "#2DD4BF" },
    { key: "humi", name: "湿度", color: "#38BDF8" },
    { key: "soil_percent", name: "土壤", color: "#5EEAD4" },
  ]);
  drawLineChart($("historyChart"), rows, [
    { key: "temp", name: "温度", color: "#2DD4BF" },
    { key: "humi", name: "空气湿度", color: "#38BDF8" },
    { key: "soil_percent", name: "土壤湿度", color: "#5EEAD4" },
    { key: "light_value", name: "光照", color: "#0EA5E9" },
    { key: "gas_adc", name: "烟雾", color: "#FB7185" },
  ]);
}

function actuatorSummary(row) {
  const items = [];
  if (Number(row.pump_state)) items.push("水泵");
  if (Number(row.light_state)) items.push("补光");
  if (Number(row.fan_state)) items.push("风扇");
  if (Number(row.buzzer_state)) items.push("蜂鸣");
  return items.length ? items.join("、") : "全部关闭";
}

function renderHistoryTable(rows) {
  const tbody = $("historyTableBody");
  if (!tbody) return;
  if (!rows.length) {
    tbody.innerHTML = `<tr><td colspan="10">没有找到符合条件的历史数据</td></tr>`;
    return;
  }
  tbody.innerHTML = rows.slice().reverse().slice(0, 120).map((row) => `
    <tr>
      <td>${escapeHtml(row.timestamp)}</td>
      <td>${fmt(row.temp)}℃</td>
      <td>${fmt(row.humi)}%</td>
      <td>${fmt(row.soil_percent)}%</td>
      <td>${fmt(row.light_value, 0)}</td>
      <td>${fmt(row.gas_adc, 0)}</td>
      <td>${escapeHtml(rainTextFromPercent(row.rain_percent, row.rain_status))}</td>
      <td><span class="${Number(row.network_online) ? "net-ok" : "net-off"}">${Number(row.network_online) ? "在线" : "离线"}</span></td>
      <td>${escapeHtml(actuatorSummary(row))}</td>
      <td>${escapeHtml(displayDiseaseName(row.dominant_problem || "--"))}</td>
    </tr>
  `).join("");
}

function updateSyncPanel(payload) {
  const runtime = payload.runtime || {};
  const sync = payload.sync || {};
  const stats = payload.stats || {};
  text("syncOnline", runtime.online ? "ONLINE" : "OFFLINE");
  text("syncLastUpdate", runtime.last_update || runtime.last_error || "等待同步");
  text("syncLocalTotal", `${stats.total || 0} 条`);
  text("syncTimeRange", stats.first_time && stats.last_time ? `${stats.first_time} ~ ${stats.last_time}` : "--");
  text("syncImported", sync.running ? "补传中" : `${sync.last_imported || 0} 条`);
  text("syncReason", sync.last_reason || "--");
  text("syncStatusText", sync.running ? "正在从树莓派拉取历史" : (sync.last_error ? `异常：${sync.last_error}` : "空闲"));
}

function updateK210(k210) {
  if (!k210) return;
  text("k210Conn", k210.connected ? "串口在线" : `离线：${k210.last_error || "等待K210"}`);
  text("k210Gesture", k210.last_gesture || "--");
  text("k210Raw", k210.last_raw || "等待 K210 通过串口输出 GESTURE:OPEN,0.96");
  text("k210Port", `${k210.port || "COM4"} / ${k210.baudrate || 115200}`);
  text("k210Confidence", k210.last_confidence ? fmt(k210.last_confidence, 2) : "--");
  text("k210Control", k210.gesture_control ? "启用" : "关闭");
  text("k210LastUpdate", k210.last_update || "--");
  const logs = k210.action_log || [];
  const log = $("k210Log");
  if (!log) return;
  log.innerHTML = logs.length ? logs.map((item) => `
    <div class="gesture-log-item">
      <small>${escapeHtml(item.timestamp)}</small>
      <b>${escapeHtml(item.gesture)} ${item.confidence ? `(${fmt(item.confidence, 2)})` : ""}</b>
      <span>${escapeHtml(item.executed ? "已联动：" : "仅记录：")}${escapeHtml(item.action || "--")}</span>
    </div>
  `).join("") : `<div class="gesture-log-item"><small>--</small><b>暂无手势</b><span>可先用模拟按钮测试平台链路</span></div>`;
}

async function refreshK210() {
  try {
    const payload = await api("/api/k210/status");
    updateK210(payload.k210);
  } catch (error) {
    text("k210Conn", `状态读取失败：${error.message}`);
  }
}

async function refreshSyncStatus() {
  try {
    const payload = await api("/api/sync/status");
    updateSyncPanel(payload);
  } catch (error) {
    text("syncOnline", "UNKNOWN");
    text("syncStatusText", error.message);
  }
}

async function loadHistoryFromFilters() {
  const params = new URLSearchParams();
  params.set("limit", "600");
  const q = $("historyKeyword")?.value.trim();
  const start = $("historyStart")?.value.trim();
  const end = $("historyEnd")?.value.trim();
  if (q) params.set("q", q);
  if (start) params.set("start", start);
  if (end) params.set("end", end);
  const history = await api(`/api/local/history?${params.toString()}`);
  appState.history = history.items || [];
  text("historySource", `local ${appState.history.length} 条`);
  text("historyChartSource", `local ${appState.history.length} 条`);
  renderHistoryTable(appState.history);
  updateCharts();
  if (history.stats) updateSyncPanel({ runtime: { online: appState.latest?.network_online }, sync: {}, stats: history.stats });
  return history;
}

async function runOfflineSync() {
  text("syncStatusText", "正在发起补传...");
  toast("正在从树莓派拉取断网期间历史数据");
  try {
    const result = await api("/api/sync/run", {
      method: "POST",
      body: JSON.stringify({ limit: 3000 }),
    });
    updateSyncPanel({ runtime: { online: true }, sync: result, stats: {} });
    await loadHistoryFromFilters();
    await refreshSyncStatus();
    toast(`补传完成，新归档 ${result.last_imported || 0} 条`);
  } catch (error) {
    text("syncStatusText", `补传失败：${error.message}`);
    toast(`补传失败：${error.message}`);
  }
}

async function mockK210Gesture(gesture) {
  try {
    const payload = await api("/api/k210/mock", {
      method: "POST",
      body: JSON.stringify({ gesture, confidence: 0.96 }),
    });
    updateK210(payload.k210);
    toast(`K210手势模拟：${gesture}`);
  } catch (error) {
    toast(`手势模拟失败：${error.message}`);
  }
}

async function refreshAll(silent = false) {
  let edgeOk = false;
  let edgeError = "";
  try {
    const status = await api("/api/edge/status");
    edgeOk = Boolean(status.ok);
    const data = status.data || status.cached;
    if (data) {
      appState.latest = data;
      updateOverview(data);
      updateDevices(data);
      updateVision(data);
    }
  } catch (error) {
    edgeError = error.message;
  }

  try {
    await loadHistoryFromFilters();
    await refreshSyncStatus();

    const events = await api("/api/local/vision-events?limit=80");
    appState.events = events.items || [];
    updateEvents(appState.events);
    await refreshK210();

    text("edgeState", edgeOk ? "ONLINE" : "OFFLINE");
    if (!silent) toast(edgeOk ? "总控平台已同步边缘节点" : `已载入本地历史，边缘离线：${edgeError || "等待恢复"}`);
  } catch (error) {
    text("edgeState", "OFFLINE");
    if (!silent) toast(`本地历史载入失败：${error.message}`);
  }
}

async function loadSettings() {
  const settings = await api("/api/settings");
  $("edgeUrl").value = settings.config.edge_url;
  $("pollInterval").value = settings.config.poll_interval_seconds;
  text("edgeAddress", settings.config.edge_url);
  text("profileEdgeUrl", settings.config.edge_url);
}

async function saveSettings() {
  const edgeUrl = $("edgeUrl").value.trim();
  const poll = Number($("pollInterval").value || 3);
  await api("/api/settings", {
    method: "POST",
    body: JSON.stringify({ edge_url: edgeUrl, poll_interval_seconds: poll }),
  });
  text("edgeAddress", edgeUrl);
  text("profileEdgeUrl", edgeUrl);
  toast("节点配置已保存");
  clearInterval(appState.timer);
  appState.timer = setInterval(() => refreshAll(true), Math.max(1, poll) * 1000);
}

async function enterPlatform() {
  $("entry").classList.add("hidden");
  $("shell").classList.remove("hidden");
  $("visionStream").src = `/api/vision/stream?ts=${Date.now()}`;
  await refreshAll();
  clearInterval(appState.timer);
  const poll = Number($("pollInterval").value || 3);
  appState.timer = setInterval(() => refreshAll(true), Math.max(1, poll) * 1000);
}

async function sendControl(actuator, mode) {
  try {
    await api("/api/edge/control", {
      method: "POST",
      body: JSON.stringify({ actuator, mode }),
    });
    toast(`${actuator} 已切换为 ${mode}`);
    await refreshAll(true);
  } catch (error) {
    toast(`控制失败：${error.message}`);
  }
}

function bindEvents() {
  $("loginButton").addEventListener("click", checkLogin);
  $("captchaCode").addEventListener("click", randomCaptcha);
  $("togglePassword").addEventListener("click", togglePassword);
  ["username", "password", "captchaInput"].forEach((id) => {
    $(id).addEventListener("keydown", (event) => {
      if (event.key === "Enter") checkLogin();
    });
  });

  $("saveSettings").addEventListener("click", saveSettings);
  $("manualRefresh").addEventListener("click", () => refreshAll());
  $("runSyncNow")?.addEventListener("click", runOfflineSync);
  $("searchHistory")?.addEventListener("click", () => loadHistoryFromFilters().then(() => refreshSyncStatus()).catch((error) => toast(`查询失败：${error.message}`)));
  $("clearHistoryFilter")?.addEventListener("click", () => {
    ["historyKeyword", "historyStart", "historyEnd"].forEach((id) => {
      if ($(id)) $(id).value = "";
    });
    loadHistoryFromFilters().then(() => refreshSyncStatus()).catch((error) => toast(`查询失败：${error.message}`));
  });
  ["historyKeyword", "historyStart", "historyEnd"].forEach((id) => {
    $(id)?.addEventListener("keydown", (event) => {
      if (event.key === "Enter") loadHistoryFromFilters().then(() => refreshSyncStatus());
    });
  });
  document.querySelectorAll("[data-gesture]").forEach((btn) => {
    btn.addEventListener("click", () => mockK210Gesture(btn.dataset.gesture));
  });
  $("localYoloButton")?.addEventListener("click", runLocalYoloTest);
  $("saveCamUrl")?.addEventListener("click", saveCameraUrl);
  $("esp32CamUrl")?.addEventListener("keydown", (event) => {
    if (event.key === "Enter") saveCameraUrl();
  });

  document.querySelectorAll(".tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".tab").forEach((x) => x.classList.remove("active"));
      document.querySelectorAll(".panel-page").forEach((x) => x.classList.remove("active"));
      tab.classList.add("active");
      $(tab.dataset.target).classList.add("active");
      text("sectionTitle", tab.textContent);
      text("sectionTag", tab.dataset.target === "vision" ? "YOLO PLANT DISEASE DIAGNOSIS" : tab.dataset.target === "gesture" ? "K210 EDGE GESTURE COPROCESSOR" : tab.dataset.target === "profile" ? "USER & NODE IDENTITY CENTER" : "CLOUD-EDGE COMMAND CENTER");
      if (tab.dataset.target === "vision") {
        $("visionStream").src = `/api/vision/stream?ts=${Date.now()}`;
      }
      if (tab.dataset.target === "gesture") refreshK210();
      setTimeout(updateCharts, 80);
    });
  });

  document.querySelectorAll("[data-actuator]").forEach((btn) => {
    btn.addEventListener("click", () => sendControl(btn.dataset.actuator, btn.dataset.mode));
  });

  window.addEventListener("resize", () => setTimeout(updateCharts, 120));
}

function drawDashboardPlaceholders() {
  drawRisk(0);
  drawGauge("tempGauge", null, 50, "#2DD4BF", "℃");
  drawGauge("humiGauge", null, 100, "#38BDF8", "%");
  drawGauge("soilGauge", null, 100, "#5EEAD4", "%");
  drawGauge("lightGauge", null, 1023, "#0EA5E9", "ADC");
  drawGauge("gasGauge", null, 1023, "#FB7185", "ADC");
  drawGauge("rainGauge", null, 100, "#60A5FA", "%");
  setBar("tempBar", 0, 50, "--");
  setBar("humiBar", 0, 100, "--");
  setBar("soilBar", 0, 100, "--");
  setBar("lightBar", 0, 1023, "--");
  setBar("gasBar", 0, 1023, "--");
}

randomCaptcha();
loadSettings().catch(() => toast("读取配置失败"));
bindEvents();
drawDashboardPlaceholders();
setCameraStream(appState.camUrl);
