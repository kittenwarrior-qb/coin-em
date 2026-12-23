import type { ReactNode } from 'react'
import { createRoot } from 'react-dom/client'
import { Mascot } from '../../fe/src/features/mascot/Mascot'
import type { MascotMood } from '../../fe/src/features/mascot/moods'

// Static design storyboard. Example table: 7 players, rules web-16-coin60/v1.
const names = ['An', 'Bình', 'Chi', 'Dũng', 'Hà', 'Khôi', 'Linh']
const colors = ['#f8c622', '#ff6f91', '#3fbbe0', '#4fb32b', '#9a6bff', '#ff8c42', '#6f8cd6']

const Seats = ({ pick, off = [] }: { pick?: number; off?: number[] }) => (
  <div className="seats">{names.map((n, i) => (
    <div key={n} className={`seat ${pick === i ? 'on' : ''} ${off.includes(i) ? 'off' : ''}`}>
      <Mascot color={colors[i]} size={46} animated={false} /><span>{n}</span>
    </div>
  ))}</div>
)
const Cards = ({ items, pick = [] }: { items: string[]; pick?: number[] }) => (
  <div className="cards">{items.map((t, i) => <div key={t} className={`card ${pick.includes(i) ? 'on' : ''}`}>{t}</div>)}</div>
)
const Note = ({ children }: { children: ReactNode }) => <div className="note">{children}</div>
const Coins = ({ r, y, g }: { r: number; y: number; g: number }) => (
  <div className="coins"><b style={{ background: '#eb3c54' }}>{r}</b><b style={{ background: '#f8c622' }}>{y}</b><b style={{ background: '#4fb32b' }}>{g}</b></div>
)

type Screen = { step: string; who: string; title: string; mood: MascotMood; color?: string; night?: boolean; body?: ReactNode; button?: string }

const screens: Screen[] = [
  { step: 'Sảnh', who: 'Mọi người', title: 'EmCoin', mood: 'vui-ve', body: <><div className="input">Tên của bạn</div><div className="input">Mã phòng</div></>, button: 'Vào phòng' },
  { step: 'Phòng chờ', who: 'Chủ phòng', title: 'Phòng EM2468', mood: 'mong-doi', body: <><Seats /><Note>7/10 người · cần ít nhất 5</Note></>, button: 'Bắt đầu' },
  { step: '1 · Nhận vai', who: 'Mỗi người (bí mật)', title: 'Bạn là Người Chữa Lành', mood: 'bat-ngo', body: <Note>Chọn một người để bảo vệ khỏi bị im lặng. Đừng để lộ vai.</Note>, button: 'Mình đã nhớ' },
  { step: '2 · Đêm', who: 'Cả bàn', title: 'Đêm bắt đầu', mood: 'tin-tuong', color: '#6f8cd6', night: true, body: <Note>Mọi người nhắm mắt lại nhé.</Note> },
  { step: '3 · Chữa lành', who: 'Người Chữa Lành', title: 'Bạn muốn bảo vệ ai?', mood: 'tin-tuong', night: true, body: <><Seats pick={3} off={[0, 1]} /><Note>Không chọn được Quản trò và Người Trao Gửi.</Note></>, button: 'Bảo vệ Dũng' },
  { step: '4 · Im lặng', who: 'Người Im Lặng', title: 'Ai sẽ im lặng?', mood: 'so-hai', night: true, body: <Seats pick={4} off={[0, 1]} />, button: 'Chọn Hà' },
  { step: '5 · Tình huống', who: 'Người Trao Gửi', title: 'Chọn thẻ Tình huống', mood: 'mong-doi', body: <Cards items={['Bạn bè không chủ động bắt chuyện', 'Kết quả kiểm tra không như mong đợi', 'Được khen vì làm việc tốt']} pick={[1]} />, button: 'Chọn thẻ này' },
  { step: '6 · Cảm xúc', who: 'Người Trao Gửi', title: 'Bạn đang cảm thấy thế nào?', mood: 'buon-ba', body: <Cards items={['Buồn bã', 'Hối hận', 'Chán nản']} pick={[0]} />, button: 'Gọi tên cảm xúc' },
  { step: '7 · Kể chuyện', who: 'Người Trao Gửi', title: 'Kể chuyện của bạn', mood: 'buon-ba', body: <Note>“Khi gặp tình huống này, mình đã cảm thấy buồn…”<br />Cả bàn chỉ lắng nghe. Bạn được quyền bỏ qua.</Note> },
  { step: '8 · Phản hồi', who: 'Người nghe', title: 'Cả bàn cùng phản hồi', mood: 'tin-tuong', body: <><Note>Gợi ý: “Có vẻ bạn cảm thấy … vì …”</Note><div className="input">Lời bạn muốn gửi</div><Coins r={0} y={3} g={3} /></>, button: 'Gửi lời' },
  { step: '9 · Phản tư', who: 'Người Trao Gửi', title: 'Chọn tối đa 3 thẻ Phản tư', mood: 'mong-doi', color: '#9a6bff', body: <Cards items={['Bạn học được điều gì?', 'Điều gì quan trọng với bạn?', 'Bạn sẽ làm gì khác đi?']} pick={[0, 2]} />, button: 'Chọn 2 thẻ' },
  { step: '10 · Chia sẻ', who: 'Người Trao Gửi', title: 'Chia sẻ suy nghĩ', mood: 'tin-tuong', color: '#ff8c42', body: <Note>Nói ra, hoặc giữ cho riêng mình nếu chưa sẵn sàng.</Note>, button: 'Mình đã chia sẻ' },
  { step: '11 · Bí kíp', who: 'Người Dẫn Lối', title: 'Chọn Bí kíp ôm', mood: 'vui-ve', color: '#ff6f91', body: <><Cards items={['Hít thở sâu', 'Vươn vai', 'Cười thật to']} pick={[0]} /><Note>Không có Người Dẫn Lối thì Người Trao Gửi chọn.</Note></>, button: 'Chọn thẻ này' },
  { step: '12 · Ôm', who: 'Cả bàn', title: 'Cả nhóm cùng ôm nhau', mood: 'vui-ve', body: <Note>Cùng hít vào… và thở ra.</Note> },
  { step: '13 · Đoán', who: 'Trừ Quản trò, Im Lặng', title: 'Ai là Người Im Lặng?', mood: 'bat-ngo', color: '#9a6bff', body: <Seats pick={5} off={[0]} />, button: 'Bình chọn Khôi' },
  { step: '14 · Công bố', who: 'Cả bàn', title: 'Người Im Lặng là Khôi!', mood: 'bat-ngo', body: <><Seats pick={5} /><Note>Hà đã bị làm im lặng ở vòng này.</Note></> },
  { step: '15 · Trao Coin', who: 'Mọi người', title: 'Trao Coin theo cảm nhận', mood: 'vui-ve', body: <><Seats pick={1} off={[2]} /><Coins r={0} y={3} g={3} /><Note>Xanh: tặng Người Trao Gửi. Vàng: tặng ai cũng được. Đỏ: chỉ Người Trao Gửi tặng.</Note></>, button: 'Tặng 1 Coin' },
  { step: '16 · Kết vòng', who: 'Cả bàn', title: 'Vòng này bạn nhận được', mood: 'mong-doi', color: '#f8c622', body: <><Coins r={2} y={4} g={0} /><Note>Mỗi đồng xu là một cái ôm.</Note></>, button: 'Vòng tiếp theo' },
  { step: 'Kết thúc', who: 'Cả bàn', title: 'Cảm ơn mình, cảm ơn bạn', mood: 'vui-ve', color: '#ff6f91', body: <><Seats /><Note>Ghi lại cảm xúc của bạn sau buổi chơi.</Note></>, button: 'Về sảnh' },
]

createRoot(document.getElementById('root')!).render(
  <main>{screens.map((s) => (
    <section key={s.step}>
      <h2>{s.step}<small>{s.who}</small></h2>
      <div className={`phone ${s.night ? 'night' : ''}`}>
        <h3>{s.title}</h3>
        <Mascot mood={s.mood} color={s.color} size={s.body && s.button ? 130 : 180} animated={false} />
        <div className="body">{s.body}</div>
        {s.button && <div className="btn">{s.button}</div>}
      </div>
    </section>
  ))}</main>,
)
