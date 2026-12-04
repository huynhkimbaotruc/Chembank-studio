import { LEVEL_BADGE, categoryLabel, levelLabel, qtypeLabel } from '../../lib/constants';
import { cn } from '../../lib/utils';
import type { Category, Level, QType } from '../../types';

export function LevelBadge({ level }: { level: Level }) {
  return <span className={cn('badge', LEVEL_BADGE[level])}>{levelLabel(level)}</span>;
}

export function QTypeBadge({ qtype }: { qtype: QType }) {
  return <span className="badge-muted">{qtypeLabel(qtype)}</span>;
}

export function CategoryBadge({ category }: { category: Category }) {
  return (
    <span
      className={cn(
        'badge',
        category === 'LT'
          ? 'bg-violet-50 text-violet-700 ring-violet-600/20 dark:bg-violet-500/10 dark:text-violet-300 dark:ring-violet-400/20'
          : 'bg-teal-50 text-teal-700 ring-teal-600/20 dark:bg-teal-500/10 dark:text-teal-300 dark:ring-teal-400/20',
      )}
    >
      {categoryLabel(category)}
    </span>
  );
}

export function UsageBadge({ count }: { count: number }) {
  return (
    <span
      className={cn(
        'text-[11px] font-medium',
        count > 0 ? 'text-orange-600 dark:text-orange-300' : 'text-slate-400 dark:text-slate-500',
      )}
    >
      Đã dùng: {count} lần
    </span>
  );
}
