"use client"

import { MotionConfig } from "motion/react"
import { BlurFade } from "@/components/magicui/blur-fade"
import { TextAnimate } from "@/components/magicui/text-animate"

// Couche « animateur » du site (skill tiqia-design, lot 0) : deux composants Magic UI, rien d'autre.
// Règles : une seule fois, au défilement, lent et discret.
// prefers-reduced-motion : MotionConfig coupe les déplacements, et .l-reveal (globals.css) force
// en plus opacité et netteté, car Magic UI anime aussi l'opacité et le flou. Le rendu reste
// identique côté serveur et client (pas d'écart d'hydratation).

export function MotionProvider({ children }: { children: React.ReactNode }) {
    return <MotionConfig reducedMotion="user">{children}</MotionConfig>
}

// accessible={false} : sinon Magic UI duplique le texte (copie sr-only + mots), ce que Google lit en double.
// Mots d'un titre qui sortent d'un léger flou l'un après l'autre. Segments en inline (et non
// inline-block) pour que les retours à la ligne ne laissent pas d'espace en début de ligne.
export function RevealText({ children, delay = 0 }: { children: string; delay?: number }) {
    return (
        <TextAnimate as="span" by="word" animation="blurIn" duration={0.6} delay={delay} once className="l-reveal whitespace-normal" segmentClassName="inline whitespace-normal" accessible={false}>
            {children}
        </TextAnimate>
    )
}

// Bloc qui arrive en fondu flouté quand il entre à l'écran.
export function RevealBlock({ children, delay = 0, className = "" }: { children: React.ReactNode; delay?: number; className?: string }) {
    return (
        <BlurFade inView inViewMargin="-80px" direction="up" offset={10} blur="6px" duration={0.6} delay={delay} className={`l-reveal ${className}`}>
            {children}
        </BlurFade>
    )
}
