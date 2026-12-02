import { restartAnim } from '../../../utils/animate';
/**
 * pages/login/index/index.ts —— 登录页
 * 流程：输入后台登记的手机号 → wx.login 取 code → 提交后端完成「手机号 + 微信」绑定。
 * 首次登录跳转完善信息页，非首次直接进入食堂首页。
 */

import { wxLogin } from '../../../api/auth';
import { setToken, setUser } from '../../../utils/auth';
import { getLoginCode } from '../../../utils/wx';
import { isValidPhone } from '../../../utils/validate';
import { error as toastError } from '../../../utils/toast';
import { ApiError } from '../../../utils/request';
import { HOME_PAGE, BIND_INFO_PAGE } from '../../../config/index';
import type { DetailEvent } from '../../../types/index';

/** 登录失败的业务错误码提示（对应 doc/API接口文档.md 错误码表） */
const LOGIN_ERROR_MESSAGES: Record<number, string> = {
  2002: '该手机号未登记，请联系管理员',
  2003: '该手机号已绑定其他微信，请用绑定的微信登录',
  2004: '当前微信已绑定其他账号，请更换微信或联系管理员解绑',
};

Page({
  onShow() {
    restartAnim(this);
  },

  data: {
    animOn: false,
    /** 输入的手机号 */
    phone: '',
    /** 手机号是否合法，控制按钮可点击状态 */
    canSubmit: false,
    /** 是否正在登录 */
    loading: false,
  },

  /** 手机号输入变化 */
  onPhoneChange(event: DetailEvent<string>) {
    const phone = event.detail;
    this.setData({
      phone,
      canSubmit: isValidPhone(phone),
    });
  },

  /** 点击登录 */
  async onLogin() {
    const { phone, canSubmit, loading } = this.data;
    // 防止重复点击与非法提交
    if (loading || !canSubmit) return;

    this.setData({ loading: true });
    try {
      const code = await getLoginCode();
      const result = await wxLogin(code, phone, true);

      // 保存登录态
      setToken(result.token);
      setUser(result.user);

      // 首次登录先完善信息，否则直接进入首页
      if (result.isFirstLogin) {
        wx.redirectTo({ url: BIND_INFO_PAGE });
      } else {
        wx.switchTab({ url: HOME_PAGE });
      }
    } catch (err) {
      // 按错误码给出明确提示，未知错误使用原始文案
      const apiError = err as ApiError;
      toastError(LOGIN_ERROR_MESSAGES[apiError.code] ?? apiError.message ?? '登录失败，请重试');
    } finally {
      this.setData({ loading: false });
    }
  },
});
