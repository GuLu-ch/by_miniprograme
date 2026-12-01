/**
 * components/form-row —— 表单行
 * 统一「左侧标签 + 右侧内容/箭头」的行样式，支持插槽放自定义控件。
 * 用法：
 *   <form-row label="运动项目" value="{{sportName}}" arrow bind:tap="openSport" />
 *   <form-row label="卡路里"><van-stepper slot="" ... /></form-row>
 */

Component({
  properties: {
    /** 左侧标签 */
    label: {
      type: String,
      value: '',
    },
    /** 右侧文本 */
    value: {
      type: String,
      value: '',
    },
    /** 是否显示右箭头 */
    arrow: {
      type: Boolean,
      value: false,
    },
    /** 是否最后一行（去掉分隔线） */
    last: {
      type: Boolean,
      value: false,
    },
    /** 右侧内容是否为主色（可点击态） */
    highlight: {
      type: Boolean,
      value: false,
    },
  },
});
