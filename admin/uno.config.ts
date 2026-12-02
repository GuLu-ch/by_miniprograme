import {
  defineConfig,
  presetWind3,
  transformerDirectives,
  transformerVariantGroup
} from 'unocss';

/** 管理端 UnoCSS 配置：只保留基础 Wind 预设和指令转换。 */
export default defineConfig({
  content: {
    pipeline: {
      exclude: ['node_modules', 'dist']
    }
  },
  theme: {
    colors: {
      primary: '#2f6fed',
      'primary-dark': '#1f56c4',
      layout: '#f4f6fa',
      ink: '#1f2733',
      muted: '#6b7788'
    }
  },
  shortcuts: {
    'card-shell': 'rounded-3 border border-solid border-#e7ebf2 bg-white shadow-sm',
    'flex-center': 'flex items-center justify-center',
    'flex-y-center': 'flex items-center'
  },
  transformers: [transformerDirectives(), transformerVariantGroup()],
  presets: [presetWind3()]
});
