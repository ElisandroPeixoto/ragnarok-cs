/** Which files assets/effects has: most units and skills have only some of them. */
const files = new Set(__EFFECT_FILES__);

export const hasEffectFile = (path: string) => files.has(path);
