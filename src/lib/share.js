// 전시 공유 링크를 클립보드에 복사해요.
// 발행한 전시는 share_slug가 있어서 /e/주소 링크를 써요 ('링크 공개' 전시도 이 링크로만 열려요).
export function shareLink(ex) {
  const origin = window.location.origin
  return ex && ex.share_slug ? `${origin}/e/${ex.share_slug}` : `${origin}/exhibitions/${ex.id}/intro`
}

// 복사에 성공하면 true
export async function copyShareLink(ex) {
  try {
    await navigator.clipboard.writeText(shareLink(ex))
    return true
  } catch {
    return false
  }
}
