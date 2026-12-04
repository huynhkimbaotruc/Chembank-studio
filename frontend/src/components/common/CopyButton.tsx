import { Check, Copy } from 'lucide-react';
import { useState, type MouseEvent } from 'react';
import { copyText, cn } from '../../lib/utils';

interface Props {
  text: string;
  className?: string;
  title?: string;
}

export default function CopyButton({ text, className, title = 'Sao chép' }: Props) {
  const [done, setDone] = useState(false);
  const onClick = async (e: MouseEvent) => {
    e.stopPropagation();
    if (await copyText(text)) {
      setDone(true);
      window.setTimeout(() => setDone(false), 1200);
    }
  };
  return (
    <button type="button" onClick={onClick} className={cn('icon-btn h-6 w-6', className)} title={title}>
      {done ? <Check className="h-3.5 w-3.5 text-emerald-500" /> : <Copy className="h-3.5 w-3.5" />}
    </button>
  );
}
