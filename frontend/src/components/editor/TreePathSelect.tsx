// Chọn vị trí trên cây 5 cấp bằng các ô chọn nối tiếp: Khối → Chương → Bài → Dạng → LT/BT.
import { ChevronRight } from 'lucide-react';
import { useMemo } from 'react';
import { TREE_LEVEL_LABELS } from '../../lib/constants';
import { ancestorIds, findNode } from '../../lib/tree';
import { cn } from '../../lib/utils';
import type { TreeNode } from '../../types';

interface Props {
  tree: TreeNode[];
  value: number | null;
  onChange: (id: number | null) => void;
  compact?: boolean;
}

export default function TreePathSelect({ tree, value, onChange, compact = false }: Props) {
  // Chuỗi id từ gốc tới nút đang chọn
  const path = useMemo(() => {
    if (value == null) return [] as number[];
    const anc = ancestorIds(tree, value);
    return anc ? [...anc, value] : [];
  }, [tree, value]);

  const levels: { options: TreeNode[]; selected: number | null }[] = [];
  let options = tree;
  for (let depth = 0; depth < 5 && options.length; depth++) {
    const selected = path[depth] ?? null;
    levels.push({ options, selected });
    if (selected == null) break;
    options = findNode(tree, selected)?.children ?? [];
  }

  return (
    <div className={cn('flex flex-wrap items-center gap-1.5', compact && 'gap-1')}>
      {levels.map((lv, depth) => (
        <div key={depth} className="flex items-center gap-1.5">
          {depth > 0 && <ChevronRight className="h-3.5 w-3.5 shrink-0 text-slate-300" />}
          <select
            className={cn('input !w-auto max-w-[15rem] !py-1.5 text-[13px]', lv.selected == null && 'text-slate-400')}
            value={lv.selected ?? ''}
            title={TREE_LEVEL_LABELS[depth + 1]}
            onChange={(e) => {
              const v = e.target.value;
              onChange(v ? Number(v) : depth > 0 ? path[depth - 1] : null);
            }}
          >
            <option value="">— {TREE_LEVEL_LABELS[depth + 1]} —</option>
            {lv.options.map((n) => (
              <option key={n.id} value={n.id}>
                {n.code} · {n.name}
              </option>
            ))}
          </select>
        </div>
      ))}
    </div>
  );
}
