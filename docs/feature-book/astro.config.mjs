// @ts-check
import { existsSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';

const data = fileURLToPath(new URL('./src/data/book.json', import.meta.url));
if (!existsSync(data)) {
  throw new Error(
    'src/data/book.json is not there: run `python3 tools/proof/feature_book_data.py` from the ' +
      'repository root, or build with `make feature-book`, which runs it first.',
  );
}
const book = JSON.parse(readFileSync(data, 'utf8'));
const briefOf = new Map(book.entries.map((entry) => [entry.name, entry.brief]));

const sidebar = [
  { label: 'Map', link: '/' },
  { label: 'Principles', link: '/principles/' },
  {
    label: 'Lists',
    items: [
      { label: 'Open questions', link: '/open/' },
      { label: 'Agent defaults', link: '/agent-defaults/' },
      { label: 'Deferred', link: '/deferred/' },
      { label: 'Not wanted', link: '/not-wanted/' },
      { label: "The owner's decisions", link: '/owner-decisions/' },
    ],
  },
  ...book.areas.map((area) => ({
    label: area.name,
    collapsed: true,
    items: area.entries
      .filter((name) => briefOf.get(name))
      .map((name) => ({ label: name, link: `/features/${briefOf.get(name)}/` })),
  })),
];

// The book is read on this Mac, so it has no `site`. Everything it shares with the documentation
// site (the fonts, the favicon, the theme's CSS, the mark) is read from docs/site by path.
export default defineConfig({
  publicDir: '../site/public',
  server: { port: 4331 },
  vite: { server: { fs: { allow: ['..'] } } },
  integrations: [
    starlight({
      title: 'Frame Job feature book',
      description:
        "Frame Job's features, what each one promises and who decided it, for whoever makes the product's decisions.",
      logo: { src: '../site/src/assets/boppa-llewyn-blocks.svg', alt: 'Boppa Llewyn' },
      favicon: '/favicon.svg',
      social: [{ icon: 'github', label: 'GitHub', href: book.meta.repo_url }],
      customCss: [
        '../site/src/fonts/font-face.css',
        '../site/src/styles/tokens.css',
        '../site/src/styles/boppa-llewyn.css',
        './src/styles/book.css',
      ],
      head: [
        {
          tag: 'link',
          attrs: {
            rel: 'preload',
            href: '/fonts/Geist-Variable-latin.woff2',
            as: 'font',
            type: 'font/woff2',
            crossorigin: 'anonymous',
          },
        },
        {
          tag: 'link',
          attrs: {
            rel: 'preload',
            href: '/fonts/GeistMono-Variable-latin.woff2',
            as: 'font',
            type: 'font/woff2',
            crossorigin: 'anonymous',
          },
        },
      ],
      expressiveCode: {
        themes: ['github-dark-default', 'github-light'],
        useStarlightUiThemeColors: true,
        styleOverrides: {
          borderRadius: '10px',
          borderColor: 'var(--sl-color-hairline-light)',
          codeLineHeight: 'calc(22 / 14)',
          frames: {
            editorTabBarBackground: 'var(--bl-surface)',
            editorTabBarBorderBottomColor: 'var(--bl-line)',
            terminalTitlebarBackground: 'var(--bl-surface)',
            terminalTitlebarForeground: 'var(--bl-ink-subtle)',
            terminalTitlebarBorderBottomColor: 'var(--bl-line)',
          },
        },
      },
      components: {
        SiteTitle: './src/components/SiteTitle.astro',
        ThemeSelect: './src/components/ThemeSelect.astro',
        PageTitle: './src/components/PageTitle.astro',
      },
      // Two entries can share one brief, so "next" could lead to the page it is on.
      pagination: false,
      sidebar,
    }),
  ],
});
