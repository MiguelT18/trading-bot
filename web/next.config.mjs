// El navegador solo habla con Next.js; este reenvía /api al servicio de Python (python -m src zentora).
const API = process.env.ZENTORA_API ?? "http://127.0.0.1:8765";

/** @type {import('next').NextConfig} */
const config = {
  agentRules: false, // Las instrucciones para agentes viven en el AGENTS.md de la raíz.
  experimental: { agentUpgrade: false },
  async rewrites() {
    return [{ source: "/api/:ruta*", destination: `${API}/api/:ruta*` }];
  },
};

export default config;
