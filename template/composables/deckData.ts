/**
 * 지금 내보이는 덱의 data 폴더. 부품은 template에 있고 데이터는 덱마다 따로 있다 (week_01/data, template/catalog/data).
 * Slidev는 덱 파일(slides.md)이 있는 폴더를 Vite의 root로 삼고, `/`로 시작하는 glob은 root에서 찾는다.
 * 그래서 아래의 `/data/*.json`은 어느 덱을 띄우든 그 덱의 data 폴더이다.
 * 개발 서버, PDF 내보내기, 정적 빌드가 모두 같은 root를 쓴다.
 */
const all = import.meta.glob('/data/*.json', { eager: true, import: 'default' }) as Record<string, any>

/** data/<file>의 내용. 파일이 없으면 undefined이다. 예: deckData('loop_sum.json'), deckData('fib.calls.json') */
export function deckData(file: string) {
  return all[`/data/${file}`]
}
