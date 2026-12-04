import { PanelLeftOpen, PanelRightOpen } from 'lucide-react';

interface Props {
  label: string;
  side: 'left' | 'right';
  onExpand: () => void;
}

// Cột đã thu gọn: thanh dọc mảnh có nút mở lại
export default function CollapsedRail({ label, side, onExpand }: Props) {
  const Icon = side === 'left' ? PanelLeftOpen : PanelRightOpen;
  return (
    <button
      onClick={onExpand}
      className="panel group flex w-10 shrink-0 cursor-pointer items-center gap-3 border-x py-3 transition hover:bg-slate-50 dark:hover:bg-white/[0.03]"
      title={`Mở ${label}`}
    >
      <Icon className="h-4 w-4 text-slate-500 group-hover:text-brand-600 dark:group-hover:text-brand-300" />
      <span className="text-xs font-medium tracking-wide text-slate-500 [writing-mode:vertical-rl]">{label}</span>
    </button>
  );
}
