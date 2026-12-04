import {
  DndContext,
  KeyboardSensor,
  PointerSensor,
  closestCenter,
  useSensor,
  useSensors,
  type DragEndEvent,
} from '@dnd-kit/core';
import {
  SortableContext,
  arrayMove,
  sortableKeyboardCoordinates,
  useSortable,
  verticalListSortingStrategy,
} from '@dnd-kit/sortable';
import { CSS } from '@dnd-kit/utilities';
import {
  ChevronRight,
  FolderTree,
  GripVertical,
  Library,
  PanelLeftClose,
  Pencil,
  Plus,
  Search,
  Trash2,
} from 'lucide-react';
import { useEffect, useMemo, useState, type ReactNode } from 'react';
import { ApiError } from '../../api/client';
import { taxonomyApi } from '../../api/taxonomy';
import { useToast } from '../../context/ToastContext';
import { MAX_DEPTH, TREE_LEVEL_LABELS } from '../../lib/constants';
import { filterTree, reorderChildren } from '../../lib/tree';
import { cn } from '../../lib/utils';
import type { TreeNode } from '../../types';
import NodeFormModal, { type NodeFormState } from './NodeFormModal';

interface Props {
  tree: TreeNode[];
  total: number;
  selectedId: number | null;
  onSelect: (id: number | null) => void;
  onChanged: () => void;
  onCollapse: () => void;
}

interface RowHandlers {
  selectedId: number | null;
  expanded: Set<number>;
  dragDisabled: boolean;
  onToggle: (id: number) => void;
  onSelect: (id: number) => void;
  onAdd: (parent: TreeNode) => void;
  onEdit: (node: TreeNode) => void;
  onDelete: (node: TreeNode) => void;
  onReorder: (parentId: number | null, ids: number[]) => void;
}

export default function TaxonomyTree({ tree, total, selectedId, onSelect, onChanged, onCollapse }: Props) {
  const { notify } = useToast();
  const [nodes, setNodes] = useState<TreeNode[]>(tree);
  const [query, setQuery] = useState('');
  const [expanded, setExpanded] = useState<Set<number>>(() => new Set(tree.map((n) => n.id)));
  const [form, setForm] = useState<NodeFormState | null>(null);

  useEffect(() => setNodes(tree), [tree]);

  // Lần đầu có dữ liệu: mở sẵn các nút gốc
  useEffect(() => {
    if (tree.length && expanded.size === 0) setExpanded(new Set(tree.map((n) => n.id)));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tree]);

  const searching = query.trim().length > 0;
  const visible = useMemo(() => filterTree(nodes, query), [nodes, query]);

  const handlers: RowHandlers = {
    selectedId,
    expanded,
    dragDisabled: searching,
    onToggle: (id) =>
      setExpanded((cur) => {
        const next = new Set(cur);
        if (next.has(id)) next.delete(id);
        else next.add(id);
        return next;
      }),
    onSelect: (id) => onSelect(id),
    onAdd: (parent) => {
      setExpanded((cur) => new Set(cur).add(parent.id));
      setForm({ mode: 'create', parent, siblings: parent.children });
    },
    onEdit: (node) => setForm({ mode: 'edit', node }),
    onDelete: async (node) => {
      if (!window.confirm(`Xóa nhánh “${node.name}” và toàn bộ nhánh con?`)) return;
      try {
        await taxonomyApi.remove(node.id, false);
      } catch (e) {
        if (e instanceof ApiError && e.status === 409) {
          if (!window.confirm(`${e.message}\n\nCác câu hỏi này sẽ bị XÓA VĨNH VIỄN. Tiếp tục?`)) return;
          try {
            await taxonomyApi.remove(node.id, true);
          } catch (e2) {
            notify((e2 as Error).message, 'error');
            return;
          }
        } else {
          notify((e as Error).message, 'error');
          return;
        }
      }
      notify('Đã xóa nhánh.');
      if (selectedId === node.id) onSelect(null);
      onChanged();
    },
    onReorder: async (parentId, ids) => {
      setNodes((cur) => reorderChildren(cur, parentId, ids));
      try {
        await taxonomyApi.reorder(parentId, ids);
      } catch (e) {
        notify((e as Error).message, 'error');
        onChanged();
      }
    },
  };

  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="flex items-center justify-between px-3 pb-2 pt-3">
        <div className="flex items-center gap-2 text-sm font-semibold text-slate-800 dark:text-slate-100">
          <FolderTree className="h-4 w-4 text-brand-600 dark:text-brand-300" />
          Cây phân loại
        </div>
        <div className="flex items-center gap-0.5">
          <button
            className="icon-btn"
            title="Thêm Khối lớp / Chuyên đề"
            onClick={() => setForm({ mode: 'create', parent: null, siblings: nodes })}
          >
            <Plus className="h-4 w-4" />
          </button>
          <button className="icon-btn" title="Thu gọn cột" onClick={onCollapse}>
            <PanelLeftClose className="h-4 w-4" />
          </button>
        </div>
      </div>

      <div className="px-3 pb-2">
        <div className="relative">
          <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-slate-400" />
          <input
            className="input !py-1.5 pl-8 text-[13px]"
            placeholder="Tìm nhánh theo tên / mã…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>
      </div>

      <div className="scroll-thin min-h-0 flex-1 overflow-y-auto px-2 pb-4">
        <button
          onClick={() => onSelect(null)}
          className={cn(
            'mb-1 flex w-full items-center gap-2 rounded-lg px-2 py-1.5 text-left text-[13px] font-medium transition',
            selectedId === null
              ? 'bg-brand-50 text-brand-700 dark:bg-brand-500/15 dark:text-brand-200'
              : 'text-slate-700 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-white/5',
          )}
        >
          <Library className="h-4 w-4" />
          <span className="flex-1">Tất cả câu hỏi</span>
          <CountPill n={total} />
        </button>

        {visible.length === 0 ? (
          <p className="px-2 py-6 text-center text-xs text-slate-400">Không có nhánh phù hợp.</p>
        ) : (
          <Branch parentId={null} items={visible} depth={0} h={handlers} forceOpen={searching} />
        )}
      </div>

      <NodeFormModal state={form} onClose={() => setForm(null)} onSaved={onChanged} />
    </div>
  );
}

function CountPill({ n }: { n: number }) {
  return (
    <span className="min-w-[1.5rem] rounded-full bg-slate-100 px-1.5 text-center text-[10.5px] font-semibold leading-[18px] text-slate-500 dark:bg-white/5 dark:text-slate-400">
      {n}
    </span>
  );
}

function Branch({
  parentId,
  items,
  depth,
  h,
  forceOpen,
}: {
  parentId: number | null;
  items: TreeNode[];
  depth: number;
  h: RowHandlers;
  forceOpen: boolean;
}) {
  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 4 } }),
    useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates }),
  );

  const onDragEnd = (e: DragEndEvent) => {
    const { active, over } = e;
    if (!over || active.id === over.id) return;
    const ids = items.map((n) => n.id);
    const from = ids.indexOf(Number(active.id));
    const to = ids.indexOf(Number(over.id));
    if (from < 0 || to < 0) return;
    h.onReorder(parentId, arrayMove(ids, from, to));
  };

  return (
    <DndContext sensors={sensors} collisionDetection={closestCenter} onDragEnd={onDragEnd}>
      <SortableContext items={items.map((n) => n.id)} strategy={verticalListSortingStrategy}>
        <ul>
          {items.map((n) => (
            <SortableRow key={n.id} node={n} depth={depth} h={h} forceOpen={forceOpen} />
          ))}
        </ul>
      </SortableContext>
    </DndContext>
  );
}

function SortableRow({ node, depth, h, forceOpen }: { node: TreeNode; depth: number; h: RowHandlers; forceOpen: boolean }) {
  const { attributes, listeners, setNodeRef, setActivatorNodeRef, transform, transition, isDragging } = useSortable({
    id: node.id,
    disabled: h.dragDisabled,
  });
  const open = forceOpen || h.expanded.has(node.id);
  const hasKids = node.children.length > 0;
  const selected = h.selectedId === node.id;

  return (
    <li
      ref={setNodeRef}
      style={{ transform: CSS.Translate.toString(transform), transition }}
      className={cn(isDragging && 'relative z-10 opacity-80')}
    >
      <div
        onClick={() => h.onSelect(node.id)}
        className={cn(
          'group flex cursor-pointer items-center gap-1 rounded-lg py-[5px] pr-1 text-[13px] transition',
          selected
            ? 'bg-brand-50 text-brand-800 dark:bg-brand-500/15 dark:text-brand-100'
            : 'text-slate-700 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-white/5',
          isDragging && 'shadow-lift ring-1 ring-brand-400/40',
        )}
        style={{ paddingLeft: depth * 14 + 2 }}
        title={`${TREE_LEVEL_LABELS[node.level] ?? ''} · ${node.path_code}`}
      >
        <button
          ref={setActivatorNodeRef}
          {...attributes}
          {...listeners}
          onClick={(e) => e.stopPropagation()}
          className={cn(
            'flex h-5 w-3.5 shrink-0 items-center justify-center text-slate-300 opacity-0 transition group-hover:opacity-100 dark:text-slate-600',
            h.dragDisabled ? 'cursor-default' : 'cursor-grab active:cursor-grabbing',
          )}
          tabIndex={-1}
          aria-label="Kéo để sắp xếp"
        >
          {!h.dragDisabled && <GripVertical className="h-3.5 w-3.5" />}
        </button>
        <button
          onClick={(e) => {
            e.stopPropagation();
            if (hasKids) h.onToggle(node.id);
          }}
          className={cn('flex h-5 w-5 shrink-0 items-center justify-center rounded', !hasKids && 'invisible')}
        >
          <ChevronRight className={cn('h-3.5 w-3.5 text-slate-400 transition-transform', open && 'rotate-90')} />
        </button>
        <span
          className={cn(
            'shrink-0 rounded px-1 font-mono text-[10.5px] font-semibold',
            node.kind === 'LT'
              ? 'bg-violet-100 text-violet-700 dark:bg-violet-500/15 dark:text-violet-300'
              : node.kind === 'BT'
                ? 'bg-teal-100 text-teal-700 dark:bg-teal-500/15 dark:text-teal-300'
                : 'bg-slate-100 text-slate-600 dark:bg-white/5 dark:text-slate-400',
          )}
        >
          {node.code}
        </span>
        <span className={cn('min-w-0 flex-1 truncate', node.level === 1 && 'font-semibold')}>{node.name}</span>

        <span className="hidden shrink-0 items-center group-hover:flex">
          {node.level < MAX_DEPTH && (
            <RowAction title="Thêm nhánh con" onClick={() => h.onAdd(node)}>
              <Plus className="h-3.5 w-3.5" />
            </RowAction>
          )}
          <RowAction title="Sửa" onClick={() => h.onEdit(node)}>
            <Pencil className="h-3 w-3" />
          </RowAction>
          <RowAction title="Xóa" danger onClick={() => h.onDelete(node)}>
            <Trash2 className="h-3 w-3" />
          </RowAction>
        </span>
        <span className="shrink-0 group-hover:hidden">
          <CountPill n={node.question_count} />
        </span>
      </div>

      {hasKids && open && <Branch parentId={node.id} items={node.children} depth={depth + 1} h={h} forceOpen={forceOpen} />}
    </li>
  );
}

function RowAction({
  title,
  onClick,
  danger,
  children,
}: {
  title: string;
  onClick: () => void;
  danger?: boolean;
  children: ReactNode;
}) {
  return (
    <button
      title={title}
      onClick={(e) => {
        e.stopPropagation();
        onClick();
      }}
      className={cn(
        'inline-flex h-6 w-6 items-center justify-center rounded-md text-slate-500 transition hover:bg-white dark:text-slate-400 dark:hover:bg-white/10',
        danger ? 'hover:text-rose-600 dark:hover:text-rose-400' : 'hover:text-brand-600 dark:hover:text-brand-300',
      )}
    >
      {children}
    </button>
  );
}
