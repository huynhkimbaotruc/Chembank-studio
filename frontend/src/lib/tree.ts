import type { TreeNode } from '../types';

export function flattenTree(nodes: TreeNode[], depth = 0, out: { node: TreeNode; depth: number }[] = []) {
  for (const n of nodes) {
    out.push({ node: n, depth });
    flattenTree(n.children, depth + 1, out);
  }
  return out;
}

export function findNode(nodes: TreeNode[], id: number): TreeNode | null {
  for (const n of nodes) {
    if (n.id === id) return n;
    const f = findNode(n.children, id);
    if (f) return f;
  }
  return null;
}

/** Danh sách id tổ tiên (từ gốc) của một nút. */
export function ancestorIds(nodes: TreeNode[], id: number, trail: number[] = []): number[] | null {
  for (const n of nodes) {
    if (n.id === id) return trail;
    const f = ancestorIds(n.children, id, [...trail, n.id]);
    if (f) return f;
  }
  return null;
}

export function reorderChildren(nodes: TreeNode[], parentId: number | null, orderedIds: number[]): TreeNode[] {
  const sortList = (list: TreeNode[]) =>
    orderedIds
      .map((id) => list.find((n) => n.id === id))
      .filter((n): n is TreeNode => !!n)
      .map((n, i) => ({ ...n, sort_order: i }));
  if (parentId === null) return sortList(nodes);
  return nodes.map((n) =>
    n.id === parentId
      ? { ...n, children: sortList(n.children) }
      : { ...n, children: reorderChildren(n.children, parentId, orderedIds) },
  );
}

/** Lọc cây theo từ khóa: giữ nút khớp + toàn bộ tổ tiên. Trả về null nếu không khớp. */
export function filterTree(nodes: TreeNode[], query: string): TreeNode[] {
  const q = query.trim().toLowerCase();
  if (!q) return nodes;
  const walk = (list: TreeNode[]): TreeNode[] =>
    list.flatMap((n) => {
      const selfMatch =
        n.name.toLowerCase().includes(q) || n.code.toLowerCase().includes(q) || n.path_code.toLowerCase().includes(q);
      const kids = selfMatch ? n.children : walk(n.children);
      return selfMatch || kids.length ? [{ ...n, children: kids }] : [];
    });
  return walk(nodes);
}

/** Gợi ý mã viết tắt cho nút con mới theo cấp. */
export function suggestCode(level: number, siblings: TreeNode[]): string {
  const prefix = level === 2 ? 'C' : level === 3 ? 'B' : level === 4 ? 'D' : '';
  if (level === 5) {
    if (!siblings.some((s) => s.code === 'LT')) return 'LT';
    if (!siblings.some((s) => s.code === 'BT')) return 'BT';
    return '';
  }
  if (!prefix) return '';
  const nums = siblings
    .map((s) => (s.code.startsWith(prefix) ? parseInt(s.code.slice(prefix.length), 10) : NaN))
    .filter((n) => !Number.isNaN(n));
  const next = (nums.length ? Math.max(...nums) : 0) + 1;
  return `${prefix}${String(next).padStart(2, '0')}`;
}
