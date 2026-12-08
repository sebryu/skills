# Agent skills

Install a skill with the [Skills CLI](https://github.com/vercel-labs/skills), which requires Node.js 22.20 or later. Choose the coding agents you want when prompted.

| Skill | What it does |
| --- | --- |
| [explainer-video](skills/explainer-video/SKILL.md) | Turns a topic, pull request, or conversation into a narrated Manim animation. |

## Explainer video

Install globally to use the skill across projects.

```sh
npx skills add sebryu/skills --skill explainer-video --global
```

To target Claude Code and Codex directly, append `--agent claude-code codex`. Omit `--global` to install in the current project only.

Install the macOS rendering prerequisites before making your first video.

```sh
brew install uv ffmpeg cairo pango pkg-config
```

Open a local agent session and try this prompt.

> Use explainer-video to make a 30-second animation explaining binary search. Use the default Kokoro voice.

The first run sets up Python 3.12 environments and downloads about 350 MB of Kokoro model files. Videos and rendering dependencies live in `~/Work/explainer-videos` by default. Set `EXPLAINER_ROOT` in the environment that launches your agent to choose another location. Apple silicon users can also configure [optional Reverb narration](skills/explainer-video/references/reverb-recording.md).

## Update or remove

```sh
npx skills update --global explainer-video
npx skills remove --global explainer-video --agent '*'
```

For a project install, use `--project` when updating and omit `--global` when removing. Removing the skill leaves your videos and rendering dependencies in the output folder.
