import { restartAnim } from '../../../utils/animate';
/**
 * pages/canteen/wish-records/index.ts —— 我的心愿菜单
 */

import { getMyWishes } from '../../../api/canteen';
import { formatDateTime } from '../../../utils/date';
import type { Wish } from '../../../types/index';


interface WishView extends Wish {
  timeText: string;
}

Page({
  data: {
    animOn: false,
    loading: true,
    list: [] as WishView[],
  },

  onShow() {
    restartAnim(this);
    this.loadList();
  },

  onPullDownRefresh() {
    this.loadList().finally(() => wx.stopPullDownRefresh());
  },

  async loadList() {
    this.setData({ loading: true });
    try {
      const rows = await getMyWishes();
      const list: WishView[] = rows.map((row) => {

        return {
          ...row,
          status: row.status,
          timeText: formatDateTime(row.createdAt),
        };
      });
      this.setData({ list, loading: false });
    } catch (err) {
      console.warn('加载心愿记录失败', err);
      this.setData({ loading: false });
    }
  },
});
