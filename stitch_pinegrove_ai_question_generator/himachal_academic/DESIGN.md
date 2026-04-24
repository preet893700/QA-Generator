---
name: Himachal Academic
colors:
  surface: '#f8f9fa'
  surface-dim: '#d9dadb'
  surface-bright: '#f8f9fa'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#f3f4f5'
  surface-container: '#edeeef'
  surface-container-high: '#e7e8e9'
  surface-container-highest: '#e1e3e4'
  on-surface: '#191c1d'
  on-surface-variant: '#414844'
  inverse-surface: '#2e3132'
  inverse-on-surface: '#f0f1f2'
  outline: '#717973'
  outline-variant: '#c1c8c2'
  surface-tint: '#3f6653'
  primary: '#012d1d'
  on-primary: '#ffffff'
  primary-container: '#1b4332'
  on-primary-container: '#86af99'
  inverse-primary: '#a5d0b9'
  secondary: '#7d5800'
  on-secondary: '#ffffff'
  secondary-container: '#ffb702'
  on-secondary-container: '#6b4b00'
  tertiary: '#20243d'
  on-tertiary: '#ffffff'
  tertiary-container: '#363a54'
  on-tertiary-container: '#a1a4c3'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#c1ecd4'
  primary-fixed-dim: '#a5d0b9'
  on-primary-fixed: '#002114'
  on-primary-fixed-variant: '#274e3d'
  secondary-fixed: '#ffdea9'
  secondary-fixed-dim: '#ffba27'
  on-secondary-fixed: '#271900'
  on-secondary-fixed-variant: '#5e4100'
  tertiary-fixed: '#dee0ff'
  tertiary-fixed-dim: '#c1c4e5'
  on-tertiary-fixed: '#161a32'
  on-tertiary-fixed-variant: '#414560'
  background: '#f8f9fa'
  on-background: '#191c1d'
  surface-variant: '#e1e3e4'
typography:
  headline-xl:
    fontFamily: Plus Jakarta Sans
    fontSize: 48px
    fontWeight: '700'
    lineHeight: '1.2'
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Plus Jakarta Sans
    fontSize: 32px
    fontWeight: '600'
    lineHeight: '1.3'
  headline-md:
    fontFamily: Plus Jakarta Sans
    fontSize: 24px
    fontWeight: '600'
    lineHeight: '1.4'
  body-lg:
    fontFamily: Inter
    fontSize: 18px
    fontWeight: '400'
    lineHeight: '1.6'
  body-md:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '400'
    lineHeight: '1.6'
  label-lg:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '600'
    lineHeight: '1.2'
    letterSpacing: 0.05em
  label-sm:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: '500'
    lineHeight: '1.2'
rounded:
  sm: 0.25rem
  DEFAULT: 0.5rem
  md: 0.75rem
  lg: 1rem
  xl: 1.5rem
  full: 9999px
spacing:
  base: 8px
  xs: 4px
  sm: 12px
  md: 24px
  lg: 48px
  xl: 80px
  gutter: 24px
  margin: 32px
  max-width: 1200px
---

## Brand & Style

The design system is rooted in the concept of "Academic Altitude," blending the prestigious heritage of elite boarding schools with the serene, formidable beauty of the Himalayas. The brand personality is scholarly, disciplined, yet refreshingly modern, aiming to evoke a sense of clarity, high achievement, and intellectual exploration.

The visual style is a fusion of **Modern Minimalism** and **Glassmorphism**. It utilizes clean, airy layouts that mirror the vastness of mountain ranges, punctuated by 3D-inspired elements that provide tactile depth. Frosted glass effects are used to represent the mountain mist, creating a sophisticated layering system that separates complex academic data from the immersive background environment. The overall aesthetic is premium and institutional, yet accessible through contemporary UI patterns.

## Colors

The palette is derived from the natural landscape of the pine forests and the intellectual tradition of the institution. 

- **Deep Pine Green (#1b4332)**: The primary brand anchor, used for headers, primary actions, and brand-heavy components. It represents stability and growth.
- **Golden Sunlight (#ffb703)**: An accent color used sparingly for high-visibility triggers, success states, and highlighting key academic achievements.
- **Mist White (#f8f9fa)**: The foundational neutral, providing a crisp, clean canvas that ensures legibility and a sense of open space.
- **Slate Grey (#4a4e69)**: Used for secondary text and structural elements like borders or shadows, providing a grounded contrast to the green and gold.

The design system defaults to a **Light Mode** to maintain a "scholarly paper" feel, utilizing semi-transparent "Mist" layers to build depth without clutter.

## Typography

This design system employs a dual-font strategy to balance character with utility. 

**Plus Jakarta Sans** serves as the headline face, chosen for its modern, clean, and geometric structure that feels both premium and approachable. It is used for all major page headings and promotional text.

**Inter** is the workhorse for body text, UI labels, and the QA generator's content. Its high x-height and neutral tone ensure maximum readability during long study sessions. For "scholarly" emphasis within body text, bold weights of Inter should be used sparingly to highlight key terms or definitions.

## Layout & Spacing

The layout follows a **Fixed Grid** philosophy to instill a sense of order and institutional rigor. A 12-column grid is used for desktop views, with a maximum content width of 1200px to prevent line lengths from becoming unreadable.

Spacing is based on an 8px rhythmic scale. Generous "air" (large margins and padding) is encouraged to reflect the expansive mountain setting. Gutters are fixed at 24px to ensure distinct separation between cards and content modules. Components should favor vertical stacks with ample white space between different sections of the QA generator to reduce cognitive load.

## Elevation & Depth

Hierarchy is established through **Glassmorphism** and soft, 3D-inspired layers. Rather than heavy traditional shadows, this design system uses:

1.  **Frosted Layers**: Surfaces use a semi-transparent Mist White (#f8f9fa) with a 12px to 20px backdrop blur. This creates a "mist over the mountains" effect.
2.  **Inner Glows**: Subtle 1px white inner borders on glass cards simulate light hitting the edge of a physical lens.
3.  **Tonal Stacking**: Darker "Deep Pine" backgrounds are used for the lowest layer (the forest floor), while active interactive elements sit on the highest, most translucent "Mist" layers.
4.  **Soft Ambient Shadows**: When shadows are necessary for 3D depth, they are diffused and tinted with Slate Grey (#4a4e69) at very low opacity (5-8%) to avoid a muddy look.

## Shapes

The shape language balances the sharp, angular nature of mountain peaks with the softness of modern UI. 

A **Rounded (level 2)** approach is standard. Containers and cards use a 0.5rem base radius, while larger "hero" glass containers or sections may scale up to 1.5rem (rounded-xl). This softness prevents the UI from feeling overly aggressive or "cold," maintaining the welcoming nature of an educational environment. Interactive elements like buttons and input fields should strictly follow the 0.5rem rounding to maintain consistency across the QA interface.

## Components

### Buttons
Primary buttons use a solid Deep Pine Green background with Mist White text. Secondary buttons utilize a Golden Sunlight outline or solid fill for high-priority "Generate" or "Submit" actions. All buttons should have a subtle 3D lift on hover, achieved via a slight upward translation and an increase in backdrop blur.

### Glass Cards
The primary container for questions and results. These feature a 60% opacity Mist White background, a 16px backdrop blur, and a 1px Slate Grey border at 10% opacity. This makes the text "float" over the 3D mountain background assets.

### Inputs & Selectors
Input fields are "Sunken" into the glass cards using a subtle inner shadow, creating a physical 3D feel. Focus states are highlighted with a 2px Deep Pine Green border.

### Progress Tracks
QA progress is tracked via a "Mountain Path" component—a custom horizontal stepper where completed steps are marked with Golden Sunlight pine tree icons, and the current step is a highlighted 3D academic symbol (like a shield or book).

### 3D Assets
Incorporate 3D low-poly mountain ranges in the background with a parallax effect. Use stylized pine trees as decorative separators or list bullets to reinforce the "Pinegrove" heritage.