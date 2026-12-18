const MAX_BODY_BYTES = 128;
const WEEK_CODE = /^[0-9a-f]{32}$/;

export function weekOf(timestamp) {
    const date = new Date(timestamp);
    date.setUTCDate(date.getUTCDate() - (date.getUTCDay() + 6) % 7);
    return date.toISOString().slice(0, 10);
}

async function readCheckIn(request) {
    const contentType = request.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase();
    if (contentType !== 'application/json' || !request.body) return null;
    const reader = request.body.getReader();
    const buffer = new Uint8Array(MAX_BODY_BYTES);
    let used = 0;
    try {
        while (true) {
            const {done, value} = await reader.read();
            if (done) break;
            if (value.length > buffer.length - used) {
                await reader.cancel();
                return null;
            }
            buffer.set(value, used);
            used += value.length;
        }
        const body = JSON.parse(new TextDecoder('utf-8', {fatal: true}).decode(buffer.subarray(0, used)));
        if (body && Object.keys(body).length === 2 && typeof body.week === 'string' &&
                typeof body.code === 'string' && body.code.length === 32 && WEEK_CODE.test(body.code)) return body;
    } catch {
        // Malformed requests carry no useful count and have no diagnostics payload.
    } finally {
        reader.releaseLock();
    }
    return null;
}

function reply(status, headers) {
    return new Response(null, {status, headers: {'Cache-Control': 'no-store', ...headers}});
}

export default {
    async fetch(request, env) {
        const url = new URL(request.url);
        if (url.pathname !== '/check-in' || url.search) return reply(404);
        if (request.method !== 'POST') return reply(405, {Allow: 'POST'});
        const checkIn = await readCheckIn(request);
        if (!checkIn || checkIn.week !== weekOf(Date.now())) return reply(400);
        try {
            await env.USAGE.prepare('INSERT INTO weekly_codes (week, code) VALUES (?, ?) ON CONFLICT DO NOTHING')
                .bind(checkIn.week, checkIn.code).run();
        } catch {
            return reply(503);
        }
        return reply(204);
    },

    async scheduled(controller, env) {
        await env.USAGE.prepare('DELETE FROM weekly_codes WHERE week < ?')
            .bind(weekOf(controller.scheduledTime)).run();
    },
};
