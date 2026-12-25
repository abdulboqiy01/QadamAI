import { CodeXml, Globe2, ShieldCheck, Terminal } from "lucide-react";
export function Stamp({ id }: { id: string }) {
  const Icon =
    (
      {
        english: Globe2,
        python: Terminal,
        frontend: CodeXml,
        security: ShieldCheck,
      } as Record<string, typeof Terminal>
    )[id] || Terminal;
  return (
    <span className={"mark " + id}>
      <Icon size={25} />
    </span>
  );
}
export function Summit() {
  return (
    <svg className="summit" aria-hidden viewBox="0 0 400 260" fill="none">
      <circle cx="283" cy="100" r="89" fill="#fff" opacity=".46" />
      <circle
        cx="283"
        cy="100"
        r="65"
        stroke="white"
        strokeDasharray="3 6"
        strokeWidth="2"
      />
      <circle cx="283" cy="100" r="48" fill="#FFD66B" />
      <path
        d="M70 230 180 104 218 142 274 83 305 119 342 102 445 196V270H0"
        fill="#9DDDD4"
      />
      <path
        d="M95 260 180 104 151 193 214 146 274 83 228 192 353 110 441 240V270"
        fill="#58BC9E"
      />
      <path
        d="M0 265 Q75 183 121 195L244 107 338 202 421 141V270"
        fill="#35A866"
      />
      <path d="M244 107 229 175 263 199 168 272H0Z" fill="#58CC80" />
      <path d="m202 138 42-31 36 37-31-13-11 10-6-10Z" fill="#fff" />
      <path d="M213 270Q250 235 336 197T410 200V270" fill="#156A57" />
      <path
        d="M119 270C172 216 263 233 206 202S245 174 244 140C261 175 176 176 221 198S217 235 163 270"
        fill="#FFFDF7"
      />
      <path d="M244 108V49" stroke="#263238" strokeWidth="3" />
      <path
        d="M246 49Q262 41 276 49T305 48L297 62 305 76Q288 83 275 76T246 76"
        fill="#FF927D"
      />
      <path
        d="M99 93h52m-28-9h17m176 9h60M54 137h30"
        stroke="white"
        strokeWidth="5"
        strokeLinecap="round"
      />
    </svg>
  );
}
