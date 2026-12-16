/**
 * root 안에서 el의 배치 좌표. transform의 영향을 받지 않는다.
 * 등장 애니메이션 중인 조상은 transform 때문에 offsetParent가 되므로, root까지 거슬러 올라가며 더한다.
 */
export function offsetWithin(el: HTMLElement, root: HTMLElement) {
  let x = 0
  let y = 0
  let node: HTMLElement | null = el
  while (node && node !== root) {
    x += node.offsetLeft
    y += node.offsetTop
    node = node.offsetParent as HTMLElement | null
  }
  return { x, y }
}
