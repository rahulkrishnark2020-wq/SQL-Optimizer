/* Local replacement for the Claude page runtime.
   - claude.use('downloads'): saves files through the browser (any extension, including .sql)
   - claude.use('sample'): sends prompts to the local server (server.py), which calls the Anthropic API
   - JSZip: tiny built-in ZIP writer so ZIP downloads work offline */
(function () {
  const enc = new TextEncoder();
  const T = new Uint32Array(256);
  for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; T[n] = c >>> 0; }
  const crc32 = b => { let c = 0xFFFFFFFF; for (let i = 0; i < b.length; i++) c = T[(c ^ b[i]) & 255] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; };

  class MiniZip {
    constructor() { this.items = []; }
    file(path, data) { this.items.push({ name: enc.encode(path), data: typeof data === 'string' ? enc.encode(data) : data }); return this; }
    async generateAsync() {
      const now = new Date(), time = (now.getHours() << 11) | (now.getMinutes() << 5) | (now.getSeconds() >> 1);
      const date = ((now.getFullYear() - 1980) << 9) | ((now.getMonth() + 1) << 5) | now.getDate();
      const parts = [], central = []; let offset = 0;
      for (const it of this.items) {
        const crc = crc32(it.data), n = it.name.length, sz = it.data.length;
        const lh = new DataView(new ArrayBuffer(30));
        lh.setUint32(0, 0x04034b50, true); lh.setUint16(4, 20, true); lh.setUint16(6, 0x0800, true); lh.setUint16(8, 0, true);
        lh.setUint16(10, time, true); lh.setUint16(12, date, true); lh.setUint32(14, crc, true); lh.setUint32(18, sz, true); lh.setUint32(22, sz, true); lh.setUint16(26, n, true); lh.setUint16(28, 0, true);
        parts.push(lh.buffer, it.name, it.data);
        const ch = new DataView(new ArrayBuffer(46));
        ch.setUint32(0, 0x02014b50, true); ch.setUint16(4, 20, true); ch.setUint16(6, 20, true); ch.setUint16(8, 0x0800, true); ch.setUint16(10, 0, true);
        ch.setUint16(12, time, true); ch.setUint16(14, date, true); ch.setUint32(16, crc, true); ch.setUint32(20, sz, true); ch.setUint32(24, sz, true); ch.setUint16(28, n, true);
        ch.setUint32(42, offset, true);
        central.push(ch.buffer, it.name);
        offset += 30 + n + sz;
      }
      const cdSize = central.reduce((a, p) => a + (p.byteLength !== undefined ? p.byteLength : p.length), 0);
      const end = new DataView(new ArrayBuffer(22));
      end.setUint32(0, 0x06054b50, true); end.setUint16(8, this.items.length, true); end.setUint16(10, this.items.length, true); end.setUint32(12, cdSize, true); end.setUint32(16, offset, true);
      return new Blob([...parts, ...central, end.buffer], { type: 'application/zip' });
    }
  }
  if (!window.JSZip) window.JSZip = MiniZip;

  const downloads = {
    async save({ filename, data }) {
      const blob = data instanceof Blob ? data : new Blob([data], { type: 'text/plain;charset=utf-8' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob); a.download = filename;
      document.body.append(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 2000);
      return { status: 'saved' };
    }
  };

  async function sample(input, opts = {}) {
    const messages = typeof input === 'string' ? [{ role: 'user', content: input }] : input;
    let res;
    try {
      res = await fetch('/api/complete', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ messages }), signal: opts.signal });
    } catch (e) {
      if (e && e.name === 'AbortError') throw { code: 'aborted', message: 'Stopped' };
      throw { code: 'server_unavailable', message: 'Cannot reach the local server. Start it with: python server.py (see README).' };
    }
    let j = {}; try { j = await res.json(); } catch (e) {}
    if (!res.ok) throw { code: j.code || 'error', message: j.error || ('Server error ' + res.status) };
    if (opts.onText) opts.onText({ text: j.text, delta: j.text });
    return { text: j.text, truncated: !!j.truncated };
  }
  sample.limits = async () => ({ images: false });

  window.claude = { use: async name => name === 'downloads' ? downloads : name === 'sample' ? sample : null };
})();
