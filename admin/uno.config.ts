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
      primary: '#646cff',
      'primary-dark': '#4b53d6',
      layout: '#f7fafc',
      ink: '#1f2225',
      muted: '#767c82'
    }
  },
  shortcuts: {
    'card-shell': 'rounded-1.5 border border-solid border-#efeff5 bg-white shadow-sm',
    'flex-center': 'flex items-center justify-center',
    'flex-y-center': 'flex items-center'
  },
  transformers: [transformerDirectives(), transformerVariantGroup()],
  presets: [presetWind3()]
});
