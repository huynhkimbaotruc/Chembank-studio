import { useState } from 'react';
import { formatBytes } from '../../api/admin';
import { LEVELS, QTYPES } from '../../lib/constants';
import { cn } from '../../lib/utils';
import type { AdminStats } from '../../types';
import { ColumnChart, HBarList, SplitBar, StatTile } from './Charts';

const fmt = (n: number) => n.toLocaleString('vi-VN');

function Card({ title, sub, children, className }: { title: string; sub?: string; children: React.ReactNode; className?: string }) {
  return (
    <section className={cn('card p-4', className)}>
      <div className="mb-3">
        <h3 className="text-sm font-semibold text-slate-900 dark:text-white">{title}</h3>
        {sub && <p className="text-xs text-slate-500 dark:text-slate-400">{sub}</p>}
      </div>
      {children}
    </section>
  );
}

export default function StatsSection({ stats }: { stats: AdminStats }) {
  const [gradeId, setGradeId] = useState<number | null>(stats.grades[0]?.id ?? null);
  const grade = stats.grades.find((g) => g.id === gradeId) ?? stats.grades[0];
  const total = stats.totals.questions;
  const lt = stats.by_category.find((c) => c.key === 'LT')?.count ?? 0;
  const bt = stats.by_category.find((c) => c.key === 'BT')?.count ?? 0;
  const st = stats.storage;
  const u = stats.usage;

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
        <StatTile label="Câu hỏi" value={fmt(total)} sub={`${fmt(stats.totals.ai_questions)} câu do AI sinh`} />
        <StatTile label="Đề đã lưu" value={fmt(stats.totals.exams)} sub={`${fmt(stats.totals.variants)} mã đề đã trộn`} />
        <StatTile label="Chưa từng dùng" value={fmt(u.unused)} sub={total ? `${Math.round((u.unused / total) * 100)}% kho câu hỏi` : undefined} />
        <StatTile label="chembank.db" value={formatBytes(st.db_size)} sub={`${stats.db.indexes} chỉ mục · FTS ${stats.db.fts ? 'bật' : 'tắt'}`} />
        <StatTile label="Thư mục ảnh" value={formatBytes(st.images_size)} sub={`${fmt(st.images_count)} file`} />
        <StatTile
          label="Lưu trữ phụ"
          value={formatBytes(st.archives_size + st.backups_size + st.trash_size)}
          sub={`${st.archives_count} gói lưu trữ · ${st.backups_count} bản sao lưu · ${st.trash_count} ảnh rác`}
          tone={st.trash_count ? 'warn' : undefined}
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="Theo Khối / Chuyên đề" sub="Số câu hỏi trong từng nhánh cấp 1">
          <HBarList data={stats.grades.map((g) => ({ key: g.id, label: g.name, value: g.count }))} total={total} />
        </Card>
        <Card title="Theo Chương" sub="Chọn khối để xem phân bố các chương">
          <div className="mb-3 flex flex-wrap gap-1.5">
            {stats.grades.map((g) => (
              <button key={g.id} className={cn('chip', grade?.id === g.id && 'chip-active')} onClick={() => setGradeId(g.id)}>
                {g.code}
              </button>
            ))}
          </div>
          {grade && (
            <HBarList
              labelWidth="w-52"
              data={grade.chapters.map((c) => ({ key: c.id, label: c.name, value: c.count }))}
              total={grade.count}
              empty="Khối này chưa có chương"
            />
          )}
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card title="Theo mức độ nhận thức">
          <HBarList
            labelWidth="w-28"
            data={stats.by_level.map((d) => ({ key: d.key, label: LEVELS.find((l) => l.value === d.key)?.label ?? d.key, value: d.count }))}
          />
        </Card>
        <Card title="Theo dạng thức">
          <HBarList
            labelWidth="w-28"
            data={stats.by_qtype.map((d) => ({ key: d.key, label: QTYPES.find((q) => q.value === d.key)?.label ?? d.key, value: d.count }))}
          />
        </Card>
        <Card title="Tỉ lệ Lý thuyết / Bài tập">
          <SplitBar a={lt} b={bt} labels={['Lý thuyết', 'Bài tập']} />
          <div className="mt-4 space-y-2.5">
            {stats.level_category.map((r) => (
              <div key={r.level}>
                <div className="mb-1 text-[11px] text-slate-500 dark:text-slate-400">{LEVELS.find((l) => l.value === r.level)?.label}</div>
                <SplitBar a={r.LT} b={r.BT} labels={['LT', 'BT']} height="h-2.5" />
              </div>
            ))}
          </div>
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card title="Tần suất sử dụng" sub="Số đề gốc khác nhau chứa câu hỏi">
          <HBarList
            labelWidth="w-28"
            total={total}
            data={[
              { key: 'u0', label: 'Chưa dùng', value: u.unused },
              { key: 'u1', label: 'Dùng 1 lần', value: u.once },
              { key: 'u2', label: 'Dùng 2–3 lần', value: u.two_three },
              { key: 'u4', label: 'Dùng ≥ 4 lần', value: u.four_plus },
            ]}
          />
        </Card>
        <Card title="Câu được dùng nhiều nhất" sub="Cân nhắc thay thế để tránh lộ đề">
          {u.top.length ? (
            <table className="w-full text-xs">
              <tbody>
                {u.top.map((t, i) => (
                  <tr key={t.smart_id} className="border-b border-slate-100 last:border-0 dark:border-ink-line/50">
                    <td className="w-6 py-1 text-slate-400">{i + 1}</td>
                    <td className="py-1">
                      <span className="smart-id">{t.smart_id}</span>
                    </td>
                    <td className="py-1 text-right tabular-nums text-slate-700 dark:text-slate-200">{t.count} đề</td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <p className="py-4 text-center text-xs text-slate-400">Chưa có đề nào được lưu</p>
          )}
        </Card>
        <Card title="Câu hỏi theo năm học" sub="Tính theo ngày tạo (năm học bắt đầu 1/9)">
          <HBarList labelWidth="w-24" data={stats.school_years.map((y) => ({ key: y.year, label: y.year, value: y.count }))} />
        </Card>
      </div>

      <Card title="Tăng trưởng 12 tháng gần nhất" sub="Số câu hỏi mới theo tháng tạo">
        <ColumnChart
          data={stats.monthly.map((m) => ({ key: m.month, label: m.month.slice(5) + '/' + m.month.slice(2, 4), hint: `Tháng ${m.month.slice(5)}/${m.month.slice(0, 4)}`, value: m.count }))}
        />
      </Card>
    </div>
  );
}
