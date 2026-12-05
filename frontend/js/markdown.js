export function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function applyInline(text) {
  if (!text) return '';
  return text
    .replace(/\[(.+?)\]\((https?:\/\/.+?)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>')
    .replace(/\*\*\*(.+?)\*\*\*/g, '<strong><em>$1</em></strong>')
    .replace(/___(.+?)___/g, '<strong><em>$1</em></strong>')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/__(.+?)__/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    .replace(/_(.+?)_/g, '<em>$1</em>')
    .replace(/`(.+?)`/g, '<code>$1</code>');
}

export function renderMarkdown(text) {
  if (!text) return '';

  const lines = text.split('\n');
  const output = [];
  let inList = false;

  for (const raw of lines) {
    const line = raw
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');

    if (/^####\s*(.+)/.test(line)) {
      if (inList) { output.push('</ul>'); inList = false; }
      output.push('<h4>' + applyInline(line.replace(/^####\s*/, '')) + '</h4>');
    } else if (/^###\s*(.+)/.test(line)) {
      if (inList) { output.push('</ul>'); inList = false; }
      output.push('<h3>' + applyInline(line.replace(/^###\s*/, '')) + '</h3>');
    } else if (/^##\s*(.+)/.test(line)) {
      if (inList) { output.push('</ul>'); inList = false; }
      output.push('<h2>' + applyInline(line.replace(/^##\s*/, '')) + '</h2>');
    } else if (/^#\s*(.+)/.test(line)) {
      if (inList) { output.push('</ul>'); inList = false; }
      output.push('<h1>' + applyInline(line.replace(/^#\s*/, '')) + '</h1>');
    } else if (/^---+$/.test(line.trim())) {
      if (inList) { output.push('</ul>'); inList = false; }
      output.push('<hr>');
    } else if (/^\s*[-*]\s*(.+)/.test(line)) {
      if (!inList) { output.push('<ul>'); inList = true; }
      output.push('<li>' + applyInline(line.replace(/^\s*[-*]\s*/, '')) + '</li>');
    } else if (/^\s*\d+\.\s*(.+)/.test(line)) {
      if (!inList) { output.push('<ul>'); inList = true; }
      output.push('<li>' + applyInline(line.replace(/^\s*\d+\.\s*/, '')) + '</li>');
    } else if (/^\s*&gt;\s*(.+)/.test(line)) {
      if (inList) { output.push('</ul>'); inList = false; }
      output.push('<blockquote>' + applyInline(line.replace(/^\s*&gt;\s*/, '')) + '</blockquote>');
    } else if (line.trim() === '') {
      if (inList) { output.push('</ul>'); inList = false; }
      output.push('<br>');
    } else {
      if (inList) { output.push('</ul>'); inList = false; }
      output.push('<p>' + applyInline(line) + '</p>');
    }
  }

  if (inList) output.push('</ul>');

  let finalHtml = output.join('');
  finalHtml = finalHtml.replace(/<p>(.*?)####\s*(.*?)<\/p>/g, '<p>$1</p><h4>$2</h4><p>');
  finalHtml = finalHtml.replace(/<p>(.*?)###\s*(.*?)<\/p>/g, '<p>$1</p><h3>$2</h3><p>');
  finalHtml = finalHtml.replace(/<p>(.*?)##\s*(.*?)<\/p>/g, '<p>$1</p><h2>$2</h2><p>');
  finalHtml = finalHtml.replace(/<p>(.*?)#\s*(.*?)<\/p>/g, '<p>$1</p><h1>$2</h1><p>');
  return finalHtml.replace(/<p>\s*<\/p>/g, '');
}
