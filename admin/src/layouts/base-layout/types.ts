/** 顶栏标签页数据 */
export interface AppTab {
  /** 路由 name */
  name: string;
  /** 展示标题 */
  title: string;
  /** 跳转路径 */
  path: string;
  /** 图标名称 */
  icon: string;
  /** 固定标签，不可关闭 */
  fixed?: boolean;
}
