// El navegador solo habla con Next.js; este reenvía /api al servicio de Python (python -m nexa servir).
const API = process.env.NEXA_API ?? "http://127.0.0.1:8765";

/** @type {import('next').NextConfig} */
const config = {
  agentRules: false, // Las instrucciones para agentes viven en el AGENTS.md de la raíz.
  // El chat espera hasta un minuto al modelo (chat.espera_s): el proxy de Next corta a los 30 s si no se le dice otra cosa.
  experimental: { agentUpgrade: false, proxyTimeout: 70_000 },
  async rewrites() {
    return [{ source: "/api/:ruta*", destination: `${API}/api/:ruta*` }];
  },
};

export default config;
