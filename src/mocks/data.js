export const me = {
  nickname: 'haneul',
  exhibitionCount: 3,
  artworkCount: 12,
  likeCount: 1421,
}

export const exhibitions = [
  {
    id: 1,
    title: '스물셋의 여름',
    status: '공개',
    startDate: '2024.07.01',
    endDate: '2024.08.31',
    artworkCount: 12,
    likeCount: 1284,
    cover: 'linear-gradient(180deg, #8fa3c4, #2e4468)',
  },
  {
    id: 2,
    title: '제주, 바람의 기록',
    status: '공개',
    startDate: '2024.09.10',
    endDate: '2024.10.31',
    artworkCount: 8,
    likeCount: 861,
    cover: 'linear-gradient(180deg, #e3d28a, #6f7a2e)',
  },
  {
    id: 3,
    title: '골목의 오후',
    status: '임시저장',
    startDate: '',
    endDate: '',
    artworkCount: 5,
    likeCount: 0,
    cover: 'linear-gradient(180deg, #d9b48c, #7a5a40)',
  },
]

export const exhibitionDetails = {
  1: {
    author: 'haneul',
    description:
      '다시는 돌아오지 못할 스물셋의 여름. 그 여름이 남긴 풍경과 감정들을 한 편의 전시로 담았습니다. 천천히 내려가며 감상해 주세요.',
  },
  2: {
    author: 'haneul',
    description: '제주의 바람이 지나간 자리를 기록했습니다.',
  },
  3: {
    author: 'haneul',
    description: '골목 끝에서 만난 오후의 빛.',
  },
}

export const artworks = [
  {
    id: 1,
    exhibitionId: 1,
    title: '바다의 오후',
    year: 2024,
    medium: '디지털 사진',
    description: '해가 기울던 바다, 그날의 공기가 아직도 선명해요.',
    image: 'linear-gradient(180deg, #8fa3c4, #2e4468)',
  },
  {
    id: 2,
    exhibitionId: 1,
    title: '여름의 골목',
    year: 2024,
    medium: '필름 스캔',
    description:
      '골목 끝에서 만난 높은 오후, 필름 특유의 색이 그 계절의 온도를 말해 주었어요.',
    image: 'linear-gradient(180deg, #e3d28a, #6f7a2e)',
  },
  {
    id: 3,
    exhibitionId: 1,
    title: '석양이 물드는 바다',
    year: 2024,
    medium: '디지털 사진',
    description: '하루의 마지막 빛이 물 위에 번졌어요.',
    image: 'linear-gradient(180deg, #f0b98a, #a8573a)',
  },
]

export const guestbook = [
  {
    id: 1,
    exhibitionId: 1,
    name: 'jiwoo',
    time: '2시간 전',
    text: '사진 한 장 한 장이 모두 여름의 온도를 담고 있는 것 같아요.',
    likes: 42,
  },
  {
    id: 2,
    exhibitionId: 1,
    name: 'sumin',
    time: '6시간 전',
    text: '필름 특유의 색감이 너무 좋아요. 어릴 때 추억이 떠올라요.',
    likes: 27,
  }, 
  {
    id: 3,
    exhibitionId: 1,
    name: 'hyeon',
    time: '1일 전',
    text: '여름의 기억이 다시 살아나는 전시였어요. 멋진 전시 감사합니다!',
    likes: 19,
  },
]

export const profile = {
  nickname: 'haneul',
  bio: '여행과 일상을 기록하는 사진가',
  exhibitionCount: 12,
  followerCount: 3421,
  followingCount: 56,
}

export const musicList = [
  { id: 0, title: '음악 없음', meta: '' },
  { id: 1, title: '잔잔한 피아노', meta: '03:12 · 피아노' },
  { id: 2, title: '따뜻한 어쿠스틱', meta: '02:40 · 어쿠스틱' },
  { id: 3, title: '밝은 아침 클래식', meta: '04:05 · 클래식' },
]

export const places = [
  { id: 1, name: '갤러리 가나', address: '서울특별시 종로구 삼일대로 27' },
  { id: 2, name: '가나아트센터', address: '서울특별시 종로구 평창30길 28' },
  { id: 3, name: '갤러리 가나 부산', address: '부산광역시 해운대구 센텀남대로 35' },
]

export const popularExhibitions = [
  {
    id: 1,
    exhibitionId: 1,
    title: '스물셋의 여름',
    likeCount: 1284,
    cover: 'linear-gradient(180deg, #bfd3e4, #5f87ab 50%, #27425c)',
  },
  {
    id: 2,
    exhibitionId: 2,
    title: '필름 속, 도쿄',
    likeCount: 986,
    cover: 'linear-gradient(180deg, #cfe0c0, #7ba05b 50%, #3c5a2b)',
  },
]

export const categories = [
  { name: '여행', cover: 'linear-gradient(180deg, #bfd3e4, #5f87ab 50%, #27425c)' },
  { name: '일상', cover: 'linear-gradient(180deg, #ead8c6, #b58e6c 50%, #5b4331)' },
  { name: '풍경', cover: 'linear-gradient(180deg, #d8e4ee, #8fa9be 50%, #4f6b80)' },
  { name: '인물', cover: 'linear-gradient(180deg, #cfe0c0, #7ba05b 50%, #3c5a2b)' },
  { name: '필름사진', cover: 'linear-gradient(180deg, #e8e2da, #c9bfb2 50%, #8e8478)' },
  { name: '음악', cover: 'linear-gradient(180deg, #f7d9b0, #e39a6b 50%, #6f7f9c)' },
  { name: '전시·예술', cover: 'linear-gradient(180deg, #f2dec4, #d9ae86 50%, #8b6f55)' },
  { name: '기타', cover: 'linear-gradient(180deg, #e8e2da, #c9bfb2 50%, #8e8478)' },
]

export const recentSearches = ['여름 전시', '사진 전시', '필름카메라']

export const suggestedSearches = ['여름 전시', '일상 기록', '여행 사진', '전시 기획']
