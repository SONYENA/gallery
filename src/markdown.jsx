// 글 블록의 마크다운(**굵게**, *기울임*, [링크](https://...))을 안전하게 그려요.
// HTML 태그는 해석하지 않고 글자 그대로 보여줘요 (React가 글자로만 그려요).
const TOKEN = /(\*\*[^*\n]+\*\*|\*[^*\n]+\*|\[[^\]\n]+\]\(\s*https?:\/\/[^)\s]+\s*\))/g

function inline(text, keyBase) {
  return text.split(TOKEN).map((part, i) => {
    if (!part) return null
    const key = `${keyBase}-${i}`
    if (part.length > 4 && part.startsWith('**') && part.endsWith('**')) return <strong key={key}>{inline(part.slice(2, -2), key)}</strong>
    if (part.length > 2 && part.startsWith('*') && part.endsWith('*')) return <em key={key}>{inline(part.slice(1, -1), key)}</em>
    const m = part.match(/^\[([^\]]+)\]\(\s*(https?:\/\/[^)\s]+)\s*\)$/)
    if (m) return <a key={key} href={m[2]} target="_blank" rel="noopener noreferrer nofollow" onClick={(e) => e.stopPropagation()}>{m[1]}</a>
    return part
  })
}

export default function Markdown({ text }) {
  return (
    <>
      {String(text || '').split('\n').map((line, i, arr) => (
        <span key={i}>
          {inline(line, i)}
          {i < arr.length - 1 && <br />}
        </span>
      ))}
    </>
  )
}
