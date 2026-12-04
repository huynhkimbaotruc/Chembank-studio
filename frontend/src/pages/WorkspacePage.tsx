import { FileQuestion, ListPlus, Loader2, PanelRightClose, Plus, ShoppingBasket, SearchX, BookOpenText } from 'lucide-react';
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { questionsApi } from '../api/questions';
import { taxonomyApi } from '../api/taxonomy';
import ExamCartPanel from '../components/cart/ExamCartPanel';
import CollapsedRail from '../components/common/CollapsedRail';
import QuestionDetailPanel from '../components/detail/QuestionDetailPanel';
import QuestionCard from '../components/questions/QuestionCard';
import QuestionEditor from '../components/questions/QuestionEditor';
import AiSimilarModal from '../components/ai/AiSimilarModal';
import QuestionFilters from '../components/questions/QuestionFilters';
import TaxonomyTree from '../components/tree/TaxonomyTree';
import { useCart } from '../context/CartContext';
import { useToast } from '../context/ToastContext';
import { findNode } from '../lib/tree';
import { cn } from '../lib/utils';
import type { Question, QuestionDetail, QuestionFilters as Filters, TreeNode } from '../types';

const PAGE_SIZE = 30;
const DEFAULT_FILTERS: Filters = { q: '', levels: [], qtypes: [], categories: [], usage: null, sort: 'smart_id' };

function usePersistentBool(key: string, initial: boolean) {
  const [v, setV] = useState<boolean>(() => {
    const raw = localStorage.getItem(key);
    return raw == null ? initial : raw === '1';
  });
  useEffect(() => localStorage.setItem(key, v ? '1' : '0'), [key, v]);
  return [v, setV] as const;
}

interface Props {
  onOpenAiSettings: () => void;
}

export default function WorkspacePage({ onOpenAiSettings }: Props) {
  const { notify } = useToast();
  const cart = useCart();

  // ---------- Cây phân loại
  const [tree, setTree] = useState<TreeNode[]>([]);
  const [totalAll, setTotalAll] = useState(0);
  const [nodeId, setNodeId] = useState<number | null>(null);

  const loadTree = useCallback(async () => {
    try {
      const r = await taxonomyApi.tree();
      setTree(r.nodes);
      setTotalAll(r.total_questions);
    } catch (e) {
      notify((e as Error).message, 'error');
    }
  }, [notify]);

  useEffect(() => {
    loadTree();
  }, [loadTree]);

  // ---------- Danh sách câu hỏi
  const [filters, setFilters] = useState<Filters>(DEFAULT_FILTERS);
  const [items, setItems] = useState<Question[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(false);
  const [listKey, setListKey] = useState(0);
  const reqId = useRef(0);
  const { refreshItems } = cart;

  const loadPage = useCallback(
    async (p: number, append: boolean) => {
      const id = ++reqId.current;
      setLoading(true);
      try {
        const r = await questionsApi.list({ ...filters, node_id: nodeId, page: p, page_size: PAGE_SIZE });
        if (id !== reqId.current) return;
        setItems((cur) => (append ? [...cur, ...r.items] : r.items));
        setTotal(r.total);
        setPage(p);
        refreshItems(r.items);
      } catch (e) {
        if (id === reqId.current) notify((e as Error).message, 'error');
      } finally {
        if (id === reqId.current) setLoading(false);
      }
    },
    [filters, nodeId, notify, refreshItems],
  );

  useEffect(() => {
    loadPage(1, false);
  }, [loadPage, listKey]);

  // ---------- Chọn câu / cột phải
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [rightTab, setRightTab] = useState<'detail' | 'cart'>('detail');
  const [detailKey, setDetailKey] = useState(0);

  const [leftCollapsed, setLeftCollapsed] = usePersistentBool('chembank.ui.leftCollapsed', false);
  const [rightCollapsed, setRightCollapsed] = usePersistentBool('chembank.ui.rightCollapsed', false);

  const selectQuestion = useCallback(
    (q: Question) => {
      setSelectedId(q.id);
      setRightTab('detail');
      setRightCollapsed(false);
    },
    [setRightCollapsed],
  );

  // ---------- Thêm / sửa / xóa
  const [editor, setEditor] = useState<{ open: boolean; editing: Question | null }>({ open: false, editing: null });
  const openCreate = () => setEditor({ open: true, editing: null });
  const openEdit = useCallback((q: Question) => setEditor({ open: true, editing: q }), []);

  const [aiSource, setAiSource] = useState<Question | null>(null);
  const openAi = useCallback((q: Question) => setAiSource(q), []);

  const refreshAll = () => {
    setListKey((k) => k + 1);
    setDetailKey((k) => k + 1);
    loadTree();
  };

  const onSaved = (q: QuestionDetail) => {
    refreshItems([q]);
    setSelectedId(q.id);
    setRightTab('detail');
    refreshAll();
  };

  const onDelete = useCallback(
    async (q: Question) => {
      const warn = q.usage_count > 0 ? `\nCâu này đã dùng trong ${q.usage_count} đề — sẽ bị gỡ khỏi các đề đó.` : '';
      if (!window.confirm(`Xóa vĩnh viễn câu hỏi ${q.smart_id}?${warn}`)) return;
      try {
        await questionsApi.remove(q.id);
        notify(`Đã xóa ${q.smart_id}.`);
        cart.remove(q.id);
        setSelectedId((cur) => (cur === q.id ? null : cur));
        setListKey((k) => k + 1);
        loadTree();
      } catch (e) {
        notify((e as Error).message, 'error');
      }
    },
    [cart, loadTree, notify],
  );

  const selectedNode = useMemo(() => (nodeId != null ? findNode(tree, nodeId) : null), [tree, nodeId]);
  const editorDefaultNode = selectedNode && selectedNode.children.length === 0 ? selectedNode.id : null;

  return (
    <div className="flex h-full min-h-0">
      {/* ===== Cột trái: cây phân loại ===== */}
      {leftCollapsed ? (
        <CollapsedRail label="Cây phân loại" side="left" onExpand={() => setLeftCollapsed(false)} />
      ) : (
        <aside className="panel w-[300px] shrink-0 border-r">
          <TaxonomyTree
            tree={tree}
            total={totalAll}
            selectedId={nodeId}
            onSelect={setNodeId}
            onChanged={refreshAll}
            onCollapse={() => setLeftCollapsed(true)}
          />
        </aside>
      )}

      {/* ===== Cột giữa: tìm kiếm + danh sách ===== */}
      <section className="flex min-w-0 flex-1 flex-col">
        <div className="border-b border-slate-200/80 bg-ivory/80 px-5 pb-3 pt-4 backdrop-blur dark:border-ink-line/60 dark:bg-ink/60">
          <div className="mb-3 flex items-center justify-between gap-3">
            <div className="min-w-0">
              <h1 className="truncate text-lg font-semibold tracking-tight text-slate-900 dark:text-white">
                {selectedNode ? selectedNode.name : 'Tất cả câu hỏi'}
              </h1>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                {selectedNode && <span className="smart-id mr-2">{selectedNode.path_code}</span>}
                {total} câu hỏi phù hợp
              </p>
            </div>
            <div className="flex shrink-0 items-center gap-2">
              {items.length > 0 && (
                <button
                  className="btn-outline"
                  title="Tick chọn tất cả câu đang hiển thị vào giỏ đề"
                  onClick={() => {
                    const added = cart.addMany(items);
                    notify(added ? `Đã chọn thêm ${added} câu vào giỏ đề.` : 'Các câu đang hiển thị đều đã có trong giỏ.');
                    setRightTab('cart');
                    setRightCollapsed(false);
                  }}
                >
                  <ListPlus className="h-4 w-4" /> Chọn cả {items.length} câu
                </button>
              )}
              <button className="btn-primary" onClick={openCreate}>
                <Plus className="h-4 w-4" /> Thêm câu hỏi
              </button>
            </div>
          </div>
          <QuestionFilters value={filters} onChange={setFilters} />
        </div>

        <div className="scroll-thin min-h-0 flex-1 overflow-y-auto px-5 py-4">
          {loading && items.length === 0 ? (
            <div className="flex justify-center py-16">
              <Loader2 className="h-6 w-6 animate-spin text-slate-400" />
            </div>
          ) : items.length === 0 ? (
            <div className="flex flex-col items-center gap-2 py-16 text-center text-sm text-slate-400">
              {filters.q || filters.levels.length || filters.qtypes.length || filters.categories.length || filters.usage ? (
                <SearchX className="h-9 w-9 text-slate-300 dark:text-slate-600" />
              ) : (
                <FileQuestion className="h-9 w-9 text-slate-300 dark:text-slate-600" />
              )}
              Không có câu hỏi nào phù hợp.
            </div>
          ) : (
            <div className="mx-auto max-w-4xl space-y-3">
              {items.map((q) => (
                <QuestionCard
                  key={q.id}
                  question={q}
                  selected={q.id === selectedId}
                  inCart={cart.has(q.id)}
                  onSelect={selectQuestion}
                  onToggleCart={cart.toggle}
                  onEdit={openEdit}
                  onDelete={onDelete}
                  onAi={openAi}
                />
              ))}
              {items.length < total && (
                <div className="flex justify-center pt-2">
                  <button className="btn-outline" onClick={() => loadPage(page + 1, true)} disabled={loading}>
                    {loading && <Loader2 className="h-4 w-4 animate-spin" />}
                    Tải thêm ({total - items.length} câu)
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      </section>

      {/* ===== Cột phải: chi tiết / giỏ đề ===== */}
      {rightCollapsed ? (
        <CollapsedRail label="Chi tiết & Giỏ đề" side="right" onExpand={() => setRightCollapsed(false)} />
      ) : (
        <aside className="panel w-[420px] shrink-0 border-l">
          <div className="flex items-center gap-1 border-b border-slate-200/80 px-2 py-2 dark:border-ink-line/60">
            <TabButton active={rightTab === 'detail'} onClick={() => setRightTab('detail')}>
              <BookOpenText className="h-4 w-4" /> Xem chi tiết & Lời giải
            </TabButton>
            <TabButton active={rightTab === 'cart'} onClick={() => setRightTab('cart')}>
              <ShoppingBasket className="h-4 w-4" /> Giỏ đề thi
              <span
                className={cn(
                  'rounded-full px-1.5 text-[10px] font-semibold leading-4',
                  cart.items.length ? 'bg-brand-600 text-white' : 'bg-slate-200 text-slate-500 dark:bg-white/10',
                )}
              >
                {cart.items.length}
              </span>
            </TabButton>
            <button className="icon-btn ml-auto" title="Thu gọn cột" onClick={() => setRightCollapsed(true)}>
              <PanelRightClose className="h-4 w-4" />
            </button>
          </div>
          <div className="scroll-thin min-h-0 flex-1 overflow-y-auto">
            {rightTab === 'detail' ? (
              <QuestionDetailPanel questionId={selectedId} refreshKey={detailKey} onEdit={openEdit} />
            ) : (
              <ExamCartPanel
                tree={tree}
                defaultNodeId={nodeId}
                onSelect={selectQuestion}
                onSaved={() => {
                  setListKey((k) => k + 1);
                  setDetailKey((k) => k + 1);
                }}
              />
            )}
          </div>
        </aside>
      )}

      <QuestionEditor
        open={editor.open}
        editing={editor.editing}
        defaultNodeId={editorDefaultNode}
        tree={tree}
        onClose={() => setEditor({ open: false, editing: null })}
        onSaved={onSaved}
      />

      <AiSimilarModal
        source={aiSource}
        onClose={() => setAiSource(null)}
        onOpenSettings={() => {
          setAiSource(null);
          onOpenAiSettings();
        }}
        onSaved={refreshAll}
      />
    </div>
  );
}

function TabButton({ active, onClick, children }: { active: boolean; onClick: () => void; children: ReactNode }) {
  return (
    <button
      onClick={onClick}
      className={cn(
        'inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-[13px] font-medium transition',
        active
          ? 'bg-slate-900/[0.06] text-slate-900 dark:bg-white/10 dark:text-white'
          : 'text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-100',
      )}
    >
      {children}
    </button>
  );
}
