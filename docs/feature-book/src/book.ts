/* The feature book's data, as tools/proof/feature_book_data.py writes it: this file alone imports
   it. Its schema's types, the address of everything a page links to, and the lists the pages show,
   each derived from `briefs`. */
import data from './data/book.json';

export type Tier = 'headline' | 'standard' | 'foundation';
export type Kind = 'owner' | 'owner-asked' | 'measured' | 'agent' | 'inferred';

export type Segment =
  | { t: 'text' | 'code'; v: string; em?: true; strong?: true }
  | { t: 'ref'; v: string; issue?: number; file?: string; principle?: string };

export interface Counts {
  owner: number;
  owner_asked: number;
  agent: number;
  measured: number;
  open: number;
}

export interface TextBlock {
  kind: 'text';
  text: Segment[];
}

export interface LineBlock {
  kind: 'line';
  id: string;
  anchor: string;
  line: number;
  /** `date` is only ever set on the two owner kinds; null there means "date not recorded". */
  tag: { kind: Kind; date: string | null; rest: Segment[] };
  text: Segment[];
}

export interface OpenBlock {
  kind: 'open';
  anchor: string;
  text: Segment[];
}

export type Block = TextBlock | LineBlock | OpenBlock;

export interface Section {
  name: string;
  id: string;
  blocks: Block[];
}

export interface Brief {
  slug: string;
  title: string;
  source: string;
  covers: string[];
  records: Segment[];
  counts: Counts;
  sections: Section[];
}

export interface Entry {
  name: string;
  tier: Tier;
  area: string;
  summary: Segment[];
  brief: string | null;
  pages: string[];
  tools: string[];
  menus: string[];
  decisions: Segment[];
}

export interface Area {
  name: string;
  slug: string;
  entries: string[];
}

export interface Principle {
  id: string;
  anchor: string;
  text: Segment[];
  cited_by: string[];
}

interface Book {
  meta: {
    repo_url: string;
    docs_url: string;
    counts: Counts &
      Record<'areas' | 'entries' | 'briefs' | 'principles' | 'lines', number>;
  };
  areas: Area[];
  entries: Entry[];
  briefs: Brief[];
  principles: Principle[];
}

const book = data as unknown as Book;

export const { meta, areas, entries, principles } = book;

const entryNamed = new Map(entries.map((entry) => [entry.name, entry]));
const briefWith = new Map(book.briefs.map((brief) => [brief.slug, brief]));
const areaNamed = new Map(areas.map((area) => [area.name, area]));

export function entryOf(name: string): Entry {
  return entryNamed.get(name)!;
}

export function briefOf(slug: string): Brief {
  return briefWith.get(slug)!;
}

/** A brief sits where its first covered entry does. */
export function homeOf(brief: Brief): Entry {
  return entryOf(brief.covers[0]);
}

/** Every brief in the map's order. */
export const briefs: Brief[] = book.briefs
  .map((brief) => ({ brief, at: entries.indexOf(homeOf(brief)) }))
  .sort((a, b) => a.at - b.at)
  .map(({ brief }) => brief);

/* Addresses. */

export const featureHref = (slug: string) => `/features/${slug}/`;
export const blockHref = (slug: string, anchor: string) => `/features/${slug}/#${anchor}`;
export const areaHref = (name: string) => `/#${areaNamed.get(name)!.slug}`;
export const agentAreaHref = (area: Area) => `/agent-defaults/${area.slug}/`;
export const principleHref = (id: string) => `/principles/#${id.toLowerCase()}`;
export const issueHref = (issue: number) => `${meta.repo_url}/issues/${issue}`;
export const decisionHref = (file: string) =>
  `${meta.repo_url}/blob/main/designs/spec/11-decisions/${file}`;
export const docsHref = (page: string) => `${meta.docs_url}/${page}/`;

/* Lists. */

export type ListedBlock = LineBlock | OpenBlock;

/** One feature's blocks on a list page. */
export interface Group {
  brief: Brief;
  blocks: ListedBlock[];
}

function groupsOf(from: Brief[], pick: (block: ListedBlock, section: Section) => boolean): Group[] {
  return from
    .map((brief) => ({
      brief,
      blocks: brief.sections.flatMap((section) =>
        section.blocks.filter(
          (block): block is ListedBlock => block.kind !== 'text' && pick(block, section),
        ),
      ),
    }))
    .filter((group) => group.blocks.length > 0);
}

export const openGroups = () => groupsOf(briefs, (block) => block.kind === 'open');

export const sectionGroups = (id: string) =>
  groupsOf(briefs, (block, section) => block.kind === 'line' && section.id === id);

export const blockCount = (groups: Group[]) =>
  groups.reduce((sum, group) => sum + group.blocks.length, 0);

/** The kinds whose behaviour the owner did not choose, in the order they are shown. */
export const AGENT_KINDS = ['agent', 'inferred', 'owner-asked'] as const satisfies Kind[];

export const AGENT_LEAD =
  "These are the lines whose behaviour the owner did not choose: an agent's default, a line inferred " +
  'from a docs page, or a change the owner asked for whose behaviour was chosen for them. A Not ' +
  "wanted or Deferred line among them still changes only on the owner's answer.";

const isAgentKind = (block: ListedBlock) =>
  block.kind === 'line' && (AGENT_KINDS as readonly Kind[]).includes(block.tag.kind);

export const agentGroups = (area: Area) =>
  groupsOf(
    briefs.filter((brief) => homeOf(brief).area === area.name),
    isAgentKind,
  );

export function kindCounts(groups: Group[]): Record<Kind, number> {
  const counts = { owner: 0, 'owner-asked': 0, measured: 0, agent: 0, inferred: 0 };
  for (const group of groups) {
    for (const block of group.blocks) if (block.kind === 'line') counts[block.tag.kind] += 1;
  }
  return counts;
}

/** The owner's own lines by date, newest first, the undated ones last. */
export function ownerDates(): { date: string | null; groups: Group[] }[] {
  const lines = groupsOf(briefs, (block) => block.kind === 'line' && block.tag.kind === 'owner');
  const dateOf = (block: ListedBlock) => (block.kind === 'line' ? block.tag.date : null);
  const dates = new Set(lines.flatMap((group) => group.blocks.map(dateOf)));
  return [...dates]
    .sort((a, b) => (b ?? '').localeCompare(a ?? ''))
    .map((date) => ({
      date,
      groups: lines
        .map(({ brief, blocks }) => ({
          brief,
          blocks: blocks.filter((block) => dateOf(block) === date),
        }))
        .filter((group) => group.blocks.length > 0),
    }));
}

export const KIND_LABELS: Record<Kind, string> = {
  owner: 'owner',
  'owner-asked': 'owner asked',
  measured: 'measured',
  agent: 'agent',
  inferred: 'inferred',
};

export const TIER_LABELS: Record<Tier, string> = {
  headline: 'Headline',
  standard: 'Standard',
  foundation: 'Foundation',
};
