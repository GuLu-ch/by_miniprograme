/**
 * animate.ts —— 入场动画重播
 * 微信页面切换（tab / 返回）不会重建节点，CSS 动画只播放一次。
 * 这里通过「先移除动画开关类、再添加」的方式，让页面每次显示都重新播放入场动画。
 *
 * 用法：
 *   1. 页面根节点加 class="{{animOn ? 'anim-on' : ''}}"
 *   2. onShow 中调用 restartAnim(this)
 */

interface AnimPage {
  data: Record<string, unknown>;
  setData: (data: Record<string, unknown>, callback?: () => void) => void;
}

/**
 * 重播入场动画
 * 依赖 app.wxss 中 `.anim-on .reveal/-pop/-fade/.by-animate-in` 的规则：
 * 没有 anim-on 时动画不生效，加上后从 0 开始播放。
 */
export const restartAnim = (page: AnimPage): void => {
  // 先关闭（动画失效）
  page.setData({ animOn: false }, () => {
    // 等一帧再打开，确保浏览器重新计算动画
    page.setData({ animOn: true });
  });
};
