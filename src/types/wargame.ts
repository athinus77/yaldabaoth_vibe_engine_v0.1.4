/**
 * Wargame / Operational Staff Map domain types for Vibe Beat Sync Engine.
 * Supports realistic topographic maps (procedural relief + optional real basemap image)
 * and Soviet/Warsaw Pact operational military symbols spanning Ancient to Modern eras.
 */

export type Point2D = [number, number]; // Normalized 0..1000 (X) x 0..560 (Y)

export type MapTheme = 'topo_day' | 'topo_night';
export type GridStyle = 'none' | 'square' | 'hex' | 'latlon';
export type SymbolStyle = 'soviet' | 'nato';

export type TerrainKind =
  | 'water'
  | 'river'
  | 'mountain'
  | 'forest'
  | 'plain'
  | 'railway'
  | 'road'
  | 'city'
  | 'fortress';

export interface TerrainFeature {
  id: string;
  kind: TerrainKind;
  label?: string;
  points: Point2D[];
  elevation?: number;
  color?: string;
}

export interface ControlZone {
  id: string;
  label?: string;
  color: string;
  opacity?: number;
  points: Point2D[];
  isAssemblyArea?: boolean;
}

export interface Frontline {
  id: string;
  points: Point2D[];
  color: string;
  style?: 'solid' | 'dashed' | 'scalloped';
  facing?: 1 | -1;
  startBeat?: number;
  endBeat?: number;
}

export type ArrowKind =
  | 'attack'
  | 'flank'
  | 'counterattack'
  | 'feint'
  | 'supply'
  | 'retreat'
  | 'defense';

export interface TacticalArrow {
  id: string;
  kind: ArrowKind;
  color: string;
  label?: string;
  points: Point2D[];
  width?: number;
  startBeat: number;
  endBeat: number;
}

/** Cross-era Soviet operational military symbol branches (Ancient -> Modern) */
export type UnitBranch =
  // Ancient & Classical
  | 'phalanx'
  | 'archer'
  | 'chariot'
  | 'cavalry'
  | 'siege'
  | 'galley'
  | 'camp'
  // Gunpowder & Napoleonic
  | 'musketeer'
  | 'cannon'
  | 'sail_ship'
  | 'fort'
  // Industrial & WWII Soviet Staff Standard
  | 'hq'
  | 'infantry'
  | 'armor'
  | 'artillery'
  | 'rocket_artillery'
  | 'airborne'
  | 'engineer'
  | 'supply_depot'
  | 'navy'
  | 'air'
  // Modern & Information Age
  | 'missile'
  | 'air_defense'
  | 'radar'
  | 'helicopter'
  | 'drone'
  | 'carrier'
  | 'submarine';

export type UnitEchelon = 'front' | 'army' | 'corps' | 'division' | 'brigade';
export type UnitStatus = 'active' | 'engaged' | 'encircled' | 'destroyed';

export interface WargameUnit {
  id: string;
  code: string;
  label?: string;
  branch: UnitBranch;
  echelon?: UnitEchelon;
  faction: 'red' | 'blue' | 'gold' | 'green' | 'neutral';
  color?: string;
  position: Point2D;
  movePath?: Point2D[];
  moveStartBeat?: number;
  moveEndBeat?: number;
  strength?: number;
  status?: UnitStatus;
  appearBeat?: number;
  headingDeg?: number;
}

export type CombatEventKind = 'clash' | 'barrage' | 'encirclement' | 'capture';

export interface CombatEvent {
  id: string;
  kind: CombatEventKind;
  position: Point2D;
  radius?: number;
  color?: string;
  label?: string;
  startBeat: number;
  endBeat?: number;
}

export interface WargameCamera {
  focusX?: number;
  focusY?: number;
  zoomFrom?: number;
  zoomTo?: number;
  panToX?: number;
  panToY?: number;
}

export interface ForceRatio {
  leftLabel: string;
  leftValue: number;
  leftColor: string;
  rightLabel: string;
  rightValue: number;
  rightColor: string;
}

export interface WargameMapConfig {
  boardWidth?: number;
  boardHeight?: number;
  mapTheme?: MapTheme;
  symbolStyle?: SymbolStyle;
  basemapImage?: string;
  mapMode?: "vector" | "hybrid" | "raster";
  autoZoom?: boolean;
  geoBounds?: { latN: number; latS: number; lonW: number; lonE: number };
  gridStyle?: GridStyle;
  scaleKm?: number;
  phase?: string;
  turnLabel?: string;
  camera?: WargameCamera;
  zones?: ControlZone[];
  terrain?: TerrainFeature[];
  frontlines?: Frontline[];
  arrows?: TacticalArrow[];
  units?: WargameUnit[];
  events?: CombatEvent[];
  forceRatio?: ForceRatio;
}
