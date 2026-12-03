// @ts-check
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';

// ─────────────────────────────────────────────────────────────────────────────
// SITE NAME: "Keyount" (pronounced kee-ount).
// To rename the project site, change `title` below — that is the one place
// the display name lives. (Page headings mention it too; search for "Keyount".)
// ─────────────────────────────────────────────────────────────────────────────

// https://astro.build/config
export default defineConfig({
	site: 'https://keyount.chandanshakya.com.np',
	integrations: [
		starlight({
			title: 'Keyount',
			description:
				'Count your words. Keep your words. A local-only daily word & key counter for Linux, Windows and macOS — no account, no network, no text stored.',
			logo: {
				src: './src/assets/logo.svg',
				alt: 'Keyount logo',
			},
			favicon: '/favicon.svg',
			social: [
				{
					icon: 'github',
					label: 'GitHub',
					href: 'https://github.com/ChandanShakya/keyount',
				},
			],
			editLink: {
				baseUrl:
					'https://github.com/ChandanShakya/keyount/edit/main/site/',
			},
			customCss: ['./src/styles/custom.css'],
			sidebar: [
				{
					label: 'Getting Started',
					items: [
						{ label: 'Install', slug: 'getting-started/install' },
						{ label: 'First run', slug: 'getting-started/first-run' },
					],
				},
				{
					label: 'Widgets',
					items: [
						{ label: 'KDE Plasma', slug: 'widgets/kde' },
						{ label: 'XFCE', slug: 'widgets/xfce' },
						{ label: 'GNOME', slug: 'widgets/gnome' },
						{ label: 'Cinnamon', slug: 'widgets/cinnamon' },
						{
							label: 'Waybar, Polybar, i3blocks, Conky, MATE/LXQt',
							slug: 'widgets/bars-and-snippets',
						},
						{ label: 'Windows tray (optional)', slug: 'widgets/windows-tray' },
						{ label: 'macOS menu bar (optional)', slug: 'widgets/macos-menubar' },
					],
				},
				{
					label: 'Guides',
					items: [
						{ label: 'Privacy', slug: 'guides/privacy' },
						{ label: 'Resource use', slug: 'guides/resource-use' },
						{ label: 'Troubleshooting', slug: 'guides/troubleshooting' },
					],
				},
				{
					label: 'Reference',
					items: [
						{ label: 'Commands', slug: 'reference/commands' },
						{ label: 'Data format', slug: 'reference/data-format' },
					],
				},
				{
					label: 'Development',
					items: [{ label: 'Development', slug: 'development' }],
				},
			],
		}),
	],
});
