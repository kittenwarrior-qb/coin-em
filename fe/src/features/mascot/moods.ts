export type MascotMood =
  | 'vui-ve' | 'gian-du' | 'chan-ghet' | 'mong-doi'
  | 'tin-tuong' | 'so-hai' | 'bat-ngo' | 'buon-ba'

type Eyes = 'happy' | 'open' | 'wide' | 'half' | 'wink' | 'tiny'
type Point = readonly [number, number]

export type MoodSpec = {
  label: string
  color: string
  eyes: Eyes
  /** Brow lift of the inner and outer end; negative is higher. */
  brow: readonly [inner: number, outer: number]
  mouth: string
  tongue?: boolean
  /** Left hand position. The right hand mirrors it unless given. */
  hand: Point
  rightHand?: Point
}

// Colours follow the eight emotions already used by the card deck.
export const MOODS: Record<MascotMood, MoodSpec> = {
  'vui-ve': { label: 'Vui vẻ', color: '#f8c622', eyes: 'happy', brow: [-4, -2],
    mouth: 'M132 196 Q160 204 188 196 Q184 232 160 232 Q136 232 132 196 Z', tongue: true, hand: [34, 112] },
  'gian-du': { label: 'Giận dữ', color: '#eb3c54', eyes: 'open', brow: [14, -8],
    mouth: 'M138 220 Q160 192 182 220 Q160 212 138 220 Z', hand: [52, 224] },
  'chan-ghet': { label: 'Chán ghét', color: '#7b4fd4', eyes: 'half', brow: [2, 6],
    mouth: 'M138 212 Q150 200 162 212 T186 206 Q168 222 138 212 Z', hand: [58, 196], rightHand: [272, 160] },
  'mong-doi': { label: 'Mong đợi', color: '#ff8c42', eyes: 'wink', brow: [-8, -6],
    mouth: 'M138 200 Q160 208 182 196 Q178 224 158 224 Q142 222 138 200 Z', tongue: true, hand: [112, 250], rightHand: [278, 108] },
  'tin-tuong': { label: 'Tin tưởng', color: '#4fb32b', eyes: 'open', brow: [-2, -2],
    mouth: 'M136 202 Q160 228 184 202 Q160 214 136 202 Z', hand: [50, 228], rightHand: [206, 236] },
  'so-hai': { label: 'Sợ hãi', color: '#2f8f7a', eyes: 'tiny', brow: [-14, 2],
    mouth: 'M140 214 Q147 202 154 212 Q160 202 167 212 Q174 202 182 214 Q161 226 140 214 Z', hand: [100, 226] },
  'bat-ngo': { label: 'Bất ngờ', color: '#3fbbe0', eyes: 'wide', brow: [-16, -14],
    mouth: 'M160 196 C180 196 180 232 160 232 C140 232 140 196 160 196 Z', tongue: true, hand: [30, 148] },
  'buon-ba': { label: 'Buồn bã', color: '#6f8cd6', eyes: 'open', brow: [-12, 8],
    mouth: 'M142 220 Q160 200 178 220 Q160 212 142 220 Z', hand: [68, 258] },
}
