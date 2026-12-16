import { useState } from 'react';
import {
  ArrowRight,
  BarChart3,
  Cpu,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Users,
  Zap,
} from 'lucide-react';

export default function LandingPage({
  theme,
  onOpenLogin,
  onQuickLogin,
  onOpenSimulator,
  eventsCount,
  blockedCount,
  settings,
  apiOnline,
}) {
  const [selectedNode, setSelectedNode] = useState('gateway');
  const [pulseType, setPulseType] = useState('normal');
  const [pulseStep, setPulseStep] = useState(0);

  const runTrafficPulse = (type) => {
    setPulseType(type);
    setPulseStep(1);
    setTimeout(() => setPulseStep(2), 450);
    setTimeout(() => setPulseStep(3), 900);
    setTimeout(() => setPulseStep(4), 1350);
    setTimeout(() => setPulseStep(0), 2800);
  };

  const nodeDetails = {
    gateway: {
      service: 'gateway:8080',
      owner: 'SV3 · Security Gateway & WAF',
      image: 'owasp/modsecurity-crs:4.31.0-nginx',
      latency: '1.8 ms',
      accent: theme.petrol,
      accentSoft: theme.petrolSoft,
      description:
        'Cửa ngõ duy nhất công khai ra host (localhost:8080). Định tuyến "/" → frontend:80 và "/api/" → backend:8000, thực thi ModSecurity v3 (SQLi 942xxx, XSS 941xxx), Nginx limit_req (120r/m + burst=45) và WAF Log Adapter.',
      metrics: ['OWASP CRS v4.31.0', 'Nginx burst=45 nodelay', 'Log Adapter → /internal/events'],
    },
    frontend: {
      service: 'frontend:80',
      owner: 'SV1 · Cloud Infra, DevOps & Frontend',
      image: 'React 19 + Vite + Tailwind CSS',
      latency: '0.9 ms',
      accent: theme.primary,
      accentSoft: theme.primarySoft,
      description:
        'Giao diện Cổng đăng ký học phần, Student Security Center và SOC Admin Dashboard. Giao tiếp cùng origin qua tiền tố /api/ với xác thực JWT Bearer Token.',
      metrics: ['Same-Origin /api/ Routing', 'JWT RBAC (student / admin)', 'Forensic Event Inspector'],
    },
    backend: {
      service: 'backend:8000',
      owner: 'SV2 · Backend, API & Database Engineer',
      image: 'Python 3.12 + FastAPI',
      latency: '6.4 ms',
      accent: theme.ochre,
      accentSoft: theme.ochreSoft,
      description:
        'Xử lý nghiệp vụ đăng ký học phần, xác thực JWT kèm kiểm tra session revocation, phân tích hành vi Bot (0–100), lưu policy settings vào DB và tiếp nhận audit log qua X-Gateway-Key.',
      metrics: ['Bot Risk Engine (0–100)', 'Session Revocation Check', 'Isolated Internal Network'],
    },
    db: {
      service: 'db:5432',
      owner: 'SV2 · Isolated Relational Persistence',
      image: 'PostgreSQL 16',
      latency: '2.1 ms',
      accent: theme.forest,
      accentSoft: theme.forestSoft,
      description:
        'Lưu trữ người dùng, phiên đăng nhập, lịch sử đăng nhập, học phần, cảnh báo sinh viên, danh sách chặn, cấu hình ngưỡng động và nhật ký sự kiện bảo mật.',
      metrics: ['Strict Backend-Only Access', '9 Relational Tables', 'Zero Public Host Exposure'],
    },
  };

  return (
    <div className="pb-20">
      <section
        style={{ borderColor: theme.border }}
        className="relative overflow-hidden border-b pt-12 pb-16 sm:pt-16 sm:pb-24"
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid lg:grid-cols-12 gap-10 lg:gap-12 items-center">
            <div className="lg:col-span-6 space-y-6">
              <div
                style={{
                  backgroundColor: theme.primarySoft,
                  color: theme.primary,
                  borderColor: theme.primaryBorder,
                }}
                className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full border text-xs font-mono font-semibold"
              >
                <ShieldCheck className="w-3.5 h-3.5" />
                DUAL-LAYER ARCHITECTURE · WAF + BEHAVIORAL BOT ENGINE
              </div>

              <h1
                style={{ color: theme.ink }}
                className="text-3xl sm:text-4xl lg:text-[42px] font-bold tracking-tight leading-[1.15]"
              >
                Architectural Edge & Behavioral Defense for{' '}
                <span style={{ color: theme.primary }}>University Portals</span>
              </h1>

              <p style={{ color: theme.inkMuted }} className="text-base sm:text-lg leading-relaxed">
                <strong>WebShield AI</strong> bảo vệ Cổng đăng ký học phần trực tuyến (
                <code
                  style={{
                    backgroundColor: theme.recessed,
                    borderColor: theme.border,
                    color: theme.ink,
                  }}
                  className="text-xs font-mono px-1.5 py-0.5 rounded border"
                >
                  localhost:8080
                </code>
                ) bằng hai tầng kiểm soát độc lập: <strong>ModSecurity + OWASP CRS 4.31.0</strong> tại biên mạng và{' '}
                <strong>FastAPI Behavioral Risk Engine</strong> chấm điểm rủi ro theo thời gian thực.
              </p>

              <div className="flex flex-wrap items-center gap-3 pt-1">
                <button
                  onClick={onOpenLogin}
                  style={{
                    backgroundColor: theme.primary,
                    color: theme.primaryText,
                  }}
                  className="inline-flex items-center gap-2 px-5 py-3 rounded-xl text-sm font-semibold shadow-xs hover:opacity-95 transition-opacity"
                >
                  Sign in or create account
                  <ArrowRight className="w-4 h-4" />
                </button>
                <a
                  href="#pipeline"
                  style={{
                    backgroundColor: theme.card,
                    color: theme.ink,
                    borderColor: theme.borderStrong,
                  }}
                  className="inline-flex items-center gap-2 px-5 py-3 rounded-xl text-sm font-semibold border hover:opacity-90 transition-opacity"
                >
                  Inspect Docker Topology
                </a>
                <button
                  onClick={onOpenSimulator}
                  style={{
                    backgroundColor: theme.vermilionSoft,
                    color: theme.vermilion,
                    borderColor: theme.vermilionBorder,
                  }}
                  className="inline-flex items-center gap-1.5 px-4 py-3 rounded-xl text-sm font-semibold border hover:opacity-90 transition-opacity"
                >
                  <Zap className="w-4 h-4" />
                  Attack Simulator
                </button>
              </div>

              <div style={{ borderColor: theme.border }} className="grid grid-cols-3 gap-4 pt-5 border-t">
                <div>
                  <p className="text-[11px] font-mono uppercase" style={{ color: theme.inkSubtle }}>
                    Sole Entrypoint
                  </p>
                  <p className="text-sm font-mono font-bold mt-0.5" style={{ color: theme.ink }}>
                    gateway:8080
                  </p>
                </div>
                <div>
                  <p className="text-[11px] font-mono uppercase" style={{ color: theme.inkSubtle }}>
                    Policy Mode
                  </p>
                  <p className="text-sm font-mono font-bold mt-0.5 uppercase" style={{ color: theme.forest }}>
                    {settings.mode}
                  </p>
                </div>
                <div>
                  <p className="text-[11px] font-mono uppercase" style={{ color: theme.inkSubtle }}>
                    Audit Telemetry
                  </p>
                  <p className="text-sm font-mono font-bold mt-0.5" style={{ color: theme.ink }}>
                    {eventsCount} events · {blockedCount} blocked
                  </p>
                </div>
              </div>
            </div>

            <div id="pipeline" className="lg:col-span-6">
              <div
                style={{
                  backgroundColor: theme.card,
                  borderColor: theme.border,
                }}
                className="rounded-2xl border shadow-xs p-5 sm:p-6"
              >
                <div
                  style={{ borderColor: theme.border }}
                  className="flex flex-wrap items-center justify-between gap-2 pb-4 border-b"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <span style={{ backgroundColor: theme.forest }} className="w-2 h-2 rounded-full" />
                      <h2 className="text-sm font-bold" style={{ color: theme.ink }}>
                        Interactive Live Traffic Pipeline
                      </h2>
                    </div>
                    <p className="text-xs mt-0.5" style={{ color: theme.inkMuted }}>
                      Nhấp vào từng node container hoặc mô phỏng gói tin đi qua hệ thống
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center gap-1.5">
                    <button
                      onClick={() => runTrafficPulse('normal')}
                      style={{
                        backgroundColor: theme.forestSoft,
                        color: theme.forest,
                        borderColor: theme.forestBorder,
                      }}
                      className="px-2.5 py-1 rounded-lg text-[11px] font-mono font-semibold border hover:opacity-85 transition-opacity"
                    >
                      Send Normal Request
                    </button>
                    <button
                      onClick={() => runTrafficPulse('sqli')}
                      style={{
                        backgroundColor: theme.vermilionSoft,
                        color: theme.vermilion,
                        borderColor: theme.vermilionBorder,
                      }}
                      className="px-2.5 py-1 rounded-lg text-[11px] font-mono font-semibold border hover:opacity-85 transition-opacity"
                    >
                      Inject SQLi Payload
                    </button>
                    <button
                      onClick={() => runTrafficPulse('bot')}
                      style={{
                        backgroundColor: theme.ochreSoft,
                        color: theme.ochre,
                        borderColor: theme.ochreBorder,
                      }}
                      className="px-2.5 py-1 rounded-lg text-[11px] font-mono font-semibold border hover:opacity-85 transition-opacity"
                    >
                      Trigger Bot Burst
                    </button>
                  </div>
                </div>

                <div
                  style={{
                    backgroundColor: theme.recessed,
                    borderColor: theme.border,
                  }}
                  className="mt-3 mb-4 min-h-[38px] flex items-center justify-between px-3.5 py-2 rounded-xl border text-xs font-mono"
                >
                  {pulseStep === 0 && (
                    <span style={{ color: theme.inkMuted }}>
                      IDLE · Client Request → http://localhost:8080/api/...
                    </span>
                  )}
                  {pulseStep > 0 && pulseType === 'normal' && (
                    <span style={{ color: theme.forest }} className="font-semibold">
                      [200 OK] GET /api/courses → gateway:8080 → backend:8000 → db:5432
                    </span>
                  )}
                  {pulseStep > 0 && pulseType === 'sqli' && (
                    <span style={{ color: theme.vermilion }} className="font-semibold">
                      [403 BLOCKED] ModSecurity CRS 942100 chặn gói tin tại gateway:8080!
                    </span>
                  )}
                  {pulseStep > 0 && pulseType === 'bot' && (
                    <span style={{ color: theme.ochre }} className="font-semibold">
                      [429 CHALLENGE] Gateway Burst Pass → FastAPI Risk Engine (Score ≥ 70)!
                    </span>
                  )}
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <button
                    onClick={() => setSelectedNode('gateway')}
                    style={{
                      backgroundColor: selectedNode === 'gateway' ? theme.petrolSoft : theme.card,
                      borderColor:
                        pulseStep === 1
                          ? pulseType === 'sqli'
                            ? theme.vermilion
                            : theme.petrol
                          : selectedNode === 'gateway'
                          ? theme.petrol
                          : theme.border,
                    }}
                    className="p-3.5 rounded-xl border-2 text-left transition-all"
                  >
                    <div className="flex items-center justify-between">
                      <span
                        style={{ backgroundColor: theme.petrol, color: '#FFFFFF' }}
                        className="text-[11px] font-mono font-bold px-2 py-0.5 rounded"
                      >
                        gateway:8080
                      </span>
                      <span style={{ color: theme.forest }} className="text-[10px] font-mono font-bold">
                        PUBLIC HOST
                      </span>
                    </div>
                    <p className="text-sm font-bold mt-2" style={{ color: theme.ink }}>
                      Nginx + ModSecurity v3
                    </p>
                    <p className="text-xs mt-0.5" style={{ color: theme.inkMuted }}>
                      OWASP CRS 4.31.0 · Reverse Proxy
                    </p>
                  </button>

                  <button
                    onClick={() => setSelectedNode('frontend')}
                    style={{
                      backgroundColor: selectedNode === 'frontend' ? theme.primarySoft : theme.card,
                      borderColor:
                        pulseStep === 2 && pulseType === 'normal'
                          ? theme.forest
                          : selectedNode === 'frontend'
                          ? theme.primary
                          : theme.border,
                    }}
                    className="p-3.5 rounded-xl border-2 text-left transition-all"
                  >
                    <div className="flex items-center justify-between">
                      <span
                        style={{ backgroundColor: theme.primary, color: theme.primaryText }}
                        className="text-[11px] font-mono font-bold px-2 py-0.5 rounded"
                      >
                        frontend:80
                      </span>
                      <span style={{ color: theme.inkSubtle }} className="text-[10px] font-mono font-bold">
                        INTERNAL
                      </span>
                    </div>
                    <p className="text-sm font-bold mt-2" style={{ color: theme.ink }}>
                      React + Vite SPA
                    </p>
                    <p className="text-xs mt-0.5" style={{ color: theme.inkMuted }}>
                      Student Portal & SOC Dashboard
                    </p>
                  </button>

                  <button
                    onClick={() => setSelectedNode('backend')}
                    style={{
                      backgroundColor: selectedNode === 'backend' ? theme.ochreSoft : theme.card,
                      borderColor:
                        pulseStep >= 2 && pulseType === 'bot'
                          ? theme.ochre
                          : pulseStep === 3 && pulseType === 'normal'
                          ? theme.forest
                          : selectedNode === 'backend'
                          ? theme.ochre
                          : theme.border,
                    }}
                    className="p-3.5 rounded-xl border-2 text-left transition-all"
                  >
                    <div className="flex items-center justify-between">
                      <span
                        style={{ backgroundColor: theme.ochre, color: '#FFFFFF' }}
                        className="text-[11px] font-mono font-bold px-2 py-0.5 rounded"
                      >
                        backend:8000
                      </span>
                      <span style={{ color: theme.inkSubtle }} className="text-[10px] font-mono font-bold">
                        INTERNAL
                      </span>
                    </div>
                    <p className="text-sm font-bold mt-2" style={{ color: theme.ink }}>
                      FastAPI Risk Engine
                    </p>
                    <p className="text-xs mt-0.5" style={{ color: theme.inkMuted }}>
                      Bot Scoring · JWT · /api/docs
                    </p>
                  </button>

                  <button
                    onClick={() => setSelectedNode('db')}
                    style={{
                      backgroundColor: selectedNode === 'db' ? theme.forestSoft : theme.card,
                      borderColor:
                        pulseStep === 4 && pulseType === 'normal'
                          ? theme.forest
                          : selectedNode === 'db'
                          ? theme.forest
                          : theme.border,
                    }}
                    className="p-3.5 rounded-xl border-2 text-left transition-all"
                  >
                    <div className="flex items-center justify-between">
                      <span
                        style={{ backgroundColor: theme.forest, color: '#FFFFFF' }}
                        className="text-[11px] font-mono font-bold px-2 py-0.5 rounded"
                      >
                        db:5432
                      </span>
                      <span style={{ color: theme.inkSubtle }} className="text-[10px] font-mono font-bold">
                        ISOLATED
                      </span>
                    </div>
                    <p className="text-sm font-bold mt-2" style={{ color: theme.ink }}>
                      PostgreSQL 16
                    </p>
                    <p className="text-xs mt-0.5" style={{ color: theme.inkMuted }}>
                      Events, Sessions & Registrations
                    </p>
                  </button>
                </div>

                <div
                  style={{
                    backgroundColor: theme.recessed,
                    borderColor: theme.border,
                  }}
                  className="mt-4 p-4 rounded-xl border"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span style={{ color: nodeDetails[selectedNode].accent }} className="text-xs font-mono font-bold">
                      {nodeDetails[selectedNode].service}
                    </span>
                    <span className="text-[11px] font-mono" style={{ color: theme.inkMuted }}>
                      Avg Latency: <strong style={{ color: theme.ink }}>{nodeDetails[selectedNode].latency}</strong>
                    </span>
                  </div>
                  <p className="text-xs font-semibold mt-1" style={{ color: theme.ink }}>
                    {nodeDetails[selectedNode].owner} ·{' '}
                    <span className="font-mono font-normal" style={{ color: theme.inkMuted }}>
                      {nodeDetails[selectedNode].image}
                    </span>
                  </p>
                  <p className="text-xs mt-1.5 leading-relaxed" style={{ color: theme.inkMuted }}>
                    {nodeDetails[selectedNode].description}
                  </p>
                  <div className="flex flex-wrap gap-1.5 mt-2.5">
                    {nodeDetails[selectedNode].metrics.map((m, idx) => (
                      <span
                        key={idx}
                        style={{
                          backgroundColor: theme.card,
                          borderColor: theme.border,
                          color: theme.ink,
                        }}
                        className="text-[11px] font-mono px-2 py-0.5 rounded border"
                      >
                        {m}
                      </span>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section id="pillars" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-16">
        <div className="max-w-2xl">
          <p className="text-xs font-mono font-bold uppercase tracking-wider" style={{ color: theme.primary }}>
            Four-Pillar Security Architecture
          </p>
          <h2 className="text-2xl sm:text-3xl font-bold mt-1" style={{ color: theme.ink }}>
            Kiến Trúc Phòng Thủ Đa Tầng WebShield AI
          </h2>
          <p className="text-sm mt-2" style={{ color: theme.inkMuted }}>
            Phân tách trách nhiệm rõ ràng giữa Edge WAF (SV3), Backend Risk Engine (SV2) và Giao diện Cổng học phần / SOC (SV1).
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5 mt-8">
          {[
            {
              tag: 'SV3 · Edge WAF',
              title: 'Edge WAF & OWASP CRS',
              desc: 'Nginx Reverse Proxy tích hợp ModSecurity v3 và OWASP CRS 4.31.0 chặn đứng SQL Injection (942xxx) và XSS (941xxx) ngay tại biên mạng.',
              footerLeft: 'POST /internal/events',
              footerRight: 'CRS 4.31',
              icon: ShieldAlert,
              accent: theme.petrol,
              accentSoft: theme.petrolSoft,
            },
            {
              tag: 'SV2 · Risk Engine',
              title: 'Behavioral Bot Detection',
              desc: 'Chấm điểm rủi ro thời gian thực (0–100) tại /api/registrations, phát hiện bot giành chỗ và kích hoạt 429 CHALLENGE_REQUIRED.',
              footerLeft: 'FastAPI Scoring',
              footerRight: '0–100 PTS',
              icon: Cpu,
              accent: theme.ochre,
              accentSoft: theme.ochreSoft,
            },
            {
              tag: 'SV1 · Student UX',
              title: 'Student Security Center',
              desc: 'Cho phép sinh viên theo dõi lịch sử đăng nhập, nhận cảnh báo bất thường và thu hồi từ xa các phiên JWT trên thiết bị lạ.',
              footerLeft: '/api/me/*',
              footerRight: 'JWT RBAC',
              icon: Users,
              accent: theme.primary,
              accentSoft: theme.primarySoft,
            },
            {
              tag: 'SV1 + SV2 · SOC',
              title: 'Admin SOC Telemetry',
              desc: 'Giám sát lưu lượng thời gian thực, điều tra chi tiết điểm rủi ro từng sự kiện (Forensics), quản lý Blocklist và điều chỉnh ngưỡng chặn động.',
              footerLeft: '/api/admin/*',
              footerRight: 'SOC READY',
              icon: BarChart3,
              accent: theme.forest,
              accentSoft: theme.forestSoft,
            },
          ].map((pillar, i) => {
            const Icon = pillar.icon;
            return (
              <div
                key={i}
                style={{ backgroundColor: theme.card, borderColor: theme.border }}
                className="rounded-2xl border p-5 flex flex-col justify-between transition-all hover:shadow-md"
              >
                <div>
                  <div className="flex items-center justify-between">
                    <div
                      style={{ backgroundColor: pillar.accentSoft, color: pillar.accent }}
                      className="w-10 h-10 rounded-xl flex items-center justify-center"
                    >
                      <Icon className="w-5 h-5" />
                    </div>
                    <span
                      style={{ backgroundColor: theme.recessed, color: theme.inkMuted }}
                      className="text-[11px] font-mono font-semibold px-2 py-0.5 rounded"
                    >
                      {pillar.tag}
                    </span>
                  </div>
                  <h3 className="text-base font-bold mt-4" style={{ color: theme.ink }}>
                    {pillar.title}
                  </h3>
                  <p className="text-xs mt-2 leading-relaxed" style={{ color: theme.inkMuted }}>
                    {pillar.desc}
                  </p>
                </div>

                <div
                  style={{ borderColor: theme.border }}
                  className="mt-5 pt-3 border-t flex items-center justify-between text-[11px] font-mono"
                >
                  <span style={{ color: theme.inkMuted }}>{pillar.footerLeft}</span>
                  <span style={{ color: pillar.accent }} className="font-bold">
                    {pillar.footerRight}
                  </span>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      <section id="roles" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-16">
        <div
          style={{ backgroundColor: theme.card, borderColor: theme.border }}
          className="rounded-2xl border p-6 sm:p-8"
        >
          <div
            style={{ borderColor: theme.border }}
            className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-6 border-b"
          >
            <div>
              <span
                style={{ color: theme.primary }}
                className="text-xs font-mono font-bold uppercase tracking-wider"
              >
                Role-Based Access Control (JWT Bearer)
              </span>
              <h2 className="text-xl sm:text-2xl font-bold mt-1" style={{ color: theme.ink }}>
                Demo sandbox accounts
              </h2>
              <p className="text-sm mt-1" style={{ color: theme.inkMuted }}>
                Tài khoản dùng chung với dữ liệu mẫu. Để tạo tài khoản cá nhân, chọn <strong>Sign in → Create account</strong>; đăng ký công khai luôn tạo vai trò student.
              </p>
            </div>
            <div
              style={{
                backgroundColor: theme.recessed,
                borderColor: theme.border,
                color: theme.inkMuted,
              }}
              className="text-xs font-mono border px-3 py-2 rounded-xl"
            >
              Header: <strong style={{ color: theme.ink }}>Authorization: Bearer &lt;token&gt;</strong>
            </div>
          </div>

          <details className="mt-5 group">
            <summary className="cursor-pointer select-none text-sm font-semibold rounded-xl px-4 py-3 border list-none flex items-center justify-between"
              style={{ color: theme.ink, backgroundColor: theme.recessed, borderColor: theme.border }}>
              <span>Show shared demo logins</span>
              <span className="text-xs font-mono" style={{ color: theme.inkMuted }}>DEMO ONLY · seeded data</span>
            </summary>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mt-4">
            <div
              style={{ backgroundColor: theme.recessed, borderColor: theme.border }}
              className="rounded-xl border p-5 flex flex-col justify-between"
            >
              <div>
                <div className="flex items-center justify-between">
                  <span
                    style={{
                      backgroundColor: theme.primarySoft,
                      color: theme.primary,
                      borderColor: theme.primaryBorder,
                    }}
                    className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-mono font-bold border"
                  >
                    <Users className="w-3.5 h-3.5" />
                    DEMO STUDENT
                  </span>
                  <span className="text-xs font-mono" style={{ color: theme.inkMuted }}>
                    sv001 … sv050
                  </span>
                </div>

                <h3 className="text-lg font-bold mt-3" style={{ color: theme.ink }}>
                  Cổng Sinh Viên & Student Security Center
                </h3>
                <p className="text-xs mt-1.5 leading-relaxed" style={{ color: theme.inkMuted }}>
                  Đăng ký học phần (<code className="font-mono">/api/registrations</code>), xem cảnh báo bảo mật cá nhân, kiểm tra lịch sử truy cập và thu hồi phiên đăng nhập lạ (<code className="font-mono">/api/me/sessions</code>).
                </p>

                <div
                  style={{ backgroundColor: theme.card, borderColor: theme.border }}
                  className="mt-4 p-3 rounded-lg border flex items-center justify-between text-xs font-mono"
                >
                  <div>
                    <span style={{ color: theme.inkSubtle }}>User:</span>{' '}
                    <strong style={{ color: theme.ink }}>sv001</strong> (Nguyễn Văn A)
                  </div>
                  <div>
                    <span style={{ color: theme.inkSubtle }}>Pass:</span>{' '}
                    <strong style={{ color: theme.ink }}>Student@123</strong>
                  </div>
                </div>
              </div>

              <button
                onClick={() => onQuickLogin('student')}
                style={{
                  backgroundColor: theme.primary,
                  color: theme.primaryText,
                }}
                className="mt-5 w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl text-sm font-semibold hover:opacity-95 transition-opacity"
              >
                Enter Student Portal (sv001)
                <ArrowRight className="w-4 h-4" />
              </button>
            </div>

            <div
              style={{ backgroundColor: theme.recessed, borderColor: theme.border }}
              className="rounded-xl border p-5 flex flex-col justify-between"
            >
              <div>
                <div className="flex items-center justify-between">
                  <span
                    style={{
                      backgroundColor: theme.petrolSoft,
                      color: theme.petrol,
                      borderColor: theme.petrolBorder,
                    }}
                    className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-mono font-bold border"
                  >
                    <Shield className="w-3.5 h-3.5" />
                    DEMO ADMIN
                  </span>
                  <span className="text-xs font-mono" style={{ color: theme.inkMuted }}>
                    SOC Operations
                  </span>
                </div>

                <h3 className="text-lg font-bold mt-3" style={{ color: theme.ink }}>
                  Admin Security Operations Dashboard
                </h3>
                <p className="text-xs mt-1.5 leading-relaxed" style={{ color: theme.inkMuted }}>
                  Theo dõi biểu đồ lưu lượng WAF/Bot (<code className="font-mono">/api/admin/stats</code>), phân tích chi tiết điểm rủi ro từng sự kiện, cấu hình ngưỡng chặn động và quản lý Blocklist.
                </p>

                <div
                  style={{ backgroundColor: theme.card, borderColor: theme.border }}
                  className="mt-4 p-3 rounded-lg border flex items-center justify-between text-xs font-mono"
                >
                  <div>
                    <span style={{ color: theme.inkSubtle }}>User:</span>{' '}
                    <strong style={{ color: theme.ink }}>admin</strong> (Security Admin)
                  </div>
                  <div>
                    <span style={{ color: theme.inkSubtle }}>Pass:</span>{' '}
                    <strong style={{ color: theme.ink }}>Admin@123</strong>
                  </div>
                </div>
              </div>

              <button
                onClick={() => onQuickLogin('admin')}
                style={{
                  backgroundColor: theme.card,
                  color: theme.ink,
                  borderColor: theme.borderStrong,
                }}
                className="mt-5 w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl text-sm font-semibold border hover:opacity-90 transition-opacity"
              >
                Enter Admin SOC Dashboard (admin)
                <ArrowRight className="w-4 h-4" />
              </button>
            </div>
          </div>
          </details>
        </div>
      </section>

      <footer className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-14">
        <div
          style={{ backgroundColor: theme.card, borderColor: theme.border }}
          className="rounded-2xl border p-5 sm:p-6 flex flex-col lg:flex-row items-start lg:items-center justify-between gap-4"
        >
          <div className="flex flex-wrap items-center gap-3">
            <span
              style={
                apiOnline
                  ? {
                      backgroundColor: theme.forestSoft,
                      color: theme.forest,
                      borderColor: theme.forestBorder,
                    }
                  : {
                      backgroundColor: theme.ochreSoft,
                      color: theme.ochre,
                      borderColor: theme.ochreBorder,
                    }
              }
              className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-mono font-semibold border"
            >
              <span
                style={{ backgroundColor: apiOnline ? theme.forest : theme.ochre }}
                className="w-2 h-2 rounded-full"
              />
              GET /api/health: {apiOnline ? 'ok (Live)' : 'preview (Mock)'}
            </span>
            <span className="text-xs font-mono" style={{ color: theme.inkMuted }}>
              Topology: <strong style={{ color: theme.ink }}>gateway:8080</strong> →{' '}
              <strong style={{ color: theme.ink }}>frontend:80</strong> |{' '}
              <strong style={{ color: theme.ink }}>backend:8000</strong> →{' '}
              <strong style={{ color: theme.ink }}>db:5432</strong>
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-4 text-xs font-mono" style={{ color: theme.inkMuted }}>
            <span>
              Swagger UI: <strong style={{ color: theme.primary }}>/api/docs</strong>
            </span>
            <span>
              Internal Events: <strong style={{ color: theme.ink }}>X-Gateway-Key</strong>
            </span>
          </div>
        </div>
      </footer>
    </div>
  );
}
