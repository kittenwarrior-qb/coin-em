/** Emi in three.js: cel shading, ink outline, mood cross-fades and recolouring. */
import * as THREE from 'three'
import { OutlineEffect } from 'three/examples/jsm/effects/OutlineEffect.js'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'

export const EMI_MOODS = {
  'vui-ve': { label: 'Vui vẻ', color: '#f2b233' },
  'gian-du': { label: 'Giận dữ', color: '#d9513c' },
  'chan-ghet': { label: 'Chán ghét', color: '#8a6bb0' },
  'mong-doi': { label: 'Mong đợi', color: '#e98a3a' },
  'tin-tuong': { label: 'Tin tưởng', color: '#86a84a' },
  'so-hai': { label: 'Sợ hãi', color: '#3f8c7c' },
  'bat-ngo': { label: 'Bất ngờ', color: '#4fa9c4' },
  'buon-ba': { label: 'Buồn bã', color: '#6d86b8' },
} as const
export type EmiMood = keyof typeof EMI_MOODS

/** Features drawn on the face stay flat and unlit so they read like ink. */
const FLAT = new Set(['FaceInk', 'EyeWhite', 'Tongue'])

export async function createEmi(canvas: HTMLCanvasElement, modelUrl: string) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true })
  const effect = new OutlineEffect(renderer, { defaultThickness: 0.0065, defaultColor: [0.09, 0.06, 0.1] })
  const scene = new THREE.Scene()
  const camera = new THREE.PerspectiveCamera(24, 1, 0.1, 50)
  scene.add(new THREE.AmbientLight(0xffffff, 1.55))
  const sun = new THREE.DirectionalLight(0xffffff, 1.7)
  sun.position.set(-3, 4, 5)
  scene.add(sun)

  const ramp = new THREE.DataTexture(new Uint8Array([95, 95, 175, 255, 255]), 5, 1, THREE.RedFormat)
  ramp.needsUpdate = true

  const gltf = await new GLTFLoader().loadAsync(modelUrl)
  const tintable: Record<string, THREE.MeshToonMaterial | THREE.MeshBasicMaterial> = {}
  gltf.scene.traverse((node) => {
    if (!(node instanceof THREE.Mesh)) return
    node.frustumCulled = false
    const source = node.material as THREE.MeshStandardMaterial
    const flat = FLAT.has(source.name)
    const material = flat
      ? new THREE.MeshBasicMaterial({ color: source.color, name: source.name })
      : new THREE.MeshToonMaterial({ color: source.color, gradientMap: ramp, name: source.name })
    if (flat || source.name === 'Lid') material.userData.outlineParameters = { visible: false }
    tintable[source.name] = material
    node.material = material
  })
  scene.add(gltf.scene)

  const mixer = new THREE.AnimationMixer(gltf.scene)
  const actions = Object.fromEntries(gltf.animations.map((clip) => [clip.name, mixer.clipAction(clip)]))
  const target = new THREE.Color()
  const white = new THREE.Color('#fff4d6')
  const dark = new THREE.Color('#3a1f22')
  let current: THREE.AnimationAction | undefined
  let skin: string | undefined
  let mood: EmiMood = 'vui-ve'

  function paint(amount: number) {
    target.set(skin ?? EMI_MOODS[mood].color)
    tintable.Body.color.lerp(target, amount)
    tintable.Lid.color.copy(tintable.Body.color)
    tintable.BodyLight.color.copy(tintable.Body.color).lerp(white, 0.42)
    tintable.BodyDeep.color.copy(tintable.Body.color).lerp(dark, 0.38)
  }

  return {
    setMood(next: EmiMood, fade = 0.25) {
      mood = next
      const action = actions[next]
      if (action === current) return
      action.reset().play()
      if (current && fade) action.crossFadeFrom(current, fade, false)
      else current?.stop()
      current = action
      if (!fade) paint(1)
    },
    setSkin(color?: string) { skin = color },
    resize(width: number, height: number, ratio = window.devicePixelRatio) {
      renderer.setPixelRatio(ratio)
      effect.setSize(width, height)
      camera.aspect = width / height
      camera.updateProjectionMatrix()
    },
    /** `angle` orbits the camera; 0 is the front. */
    render(delta: number, angle = 0) {
      mixer.update(delta)
      paint(Math.min(1, delta * 10))
      camera.position.set(Math.sin(angle) * 10.4, 2.35, Math.cos(angle) * 10.4)
      camera.lookAt(0, 1.67, 0)
      effect.render(scene, camera)
    },
    dispose() { renderer.dispose() },
  }
}
