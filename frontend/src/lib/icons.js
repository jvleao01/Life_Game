import {
  Apple, BatteryCharging, Bed, Bike, BookOpen, Brain, Briefcase, Circle, Code, Coffee, Droplets, Dumbbell,
  Flame, Footprints, Gift, GraduationCap, Heart, HeartPulse, Laptop, Leaf, MessageCircle, Moon, Music,
  PenLine, Salad, Smile, Star, Sun, Target, Timer, Trophy,
} from 'lucide-react';

/** Ícones disponíveis para atributos e tarefas (nome salvo no banco -> componente). */
export const ICONS = {
  Dumbbell, HeartPulse, BatteryCharging, BookOpen, Target, Heart, Brain, Coffee, Apple, Moon, Bike,
  Footprints, Briefcase, GraduationCap, PenLine, MessageCircle, Gift, Music, Sun, Droplets, Salad, Bed,
  Timer, Code, Laptop, Leaf, Smile, Star, Trophy, Flame,
};

export function getIcon(name) {
  return ICONS[name] ?? Circle;
}
