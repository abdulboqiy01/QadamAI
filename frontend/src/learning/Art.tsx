import { useId } from "react";
export function Buddy({ mood = "happy" }: { mood?: string }) {
  const id = useId(),
    joy = ["win", "congrats"].includes(mood),
    think = mood === "think";
  return (
    <svg className={"buddy " + mood} viewBox="0 0 204 190" aria-hidden>
      <defs>
        <linearGradient id={id} x2=".25" y2="1">
          <stop stopColor="#ffcf79" />
          <stop offset="1" stopColor="#ed8946" />
        </linearGradient>
      </defs>
      <ellipse cx="105" cy="174" rx="72" ry="10" fill="#327263" opacity=".14" />
      <g className="float">
        <path
          d="M138 145 Q192 156 184 99 Q213 149 176 163 Q148 173 131 157"
          fill="#ef9043"
          stroke="#a35330"
          strokeWidth="3"
        />
        <path d="M182 130 Q187 107 184 99 Q197 120 194 136Z" fill="#fff5db" />
        <g
          stroke="#a85433"
          strokeWidth="3.4"
          strokeLinejoin="round"
          fill={`url(#${id})`}
        >
          <ellipse cx="104" cy="132" rx="47" ry="42" />
          <ellipse cx="76" cy="164" rx="20" ry="11" />
          <ellipse cx="132" cy="164" rx="20" ry="11" />
          <path
            d={
              joy
                ? "M69 120Q18 79 14 108Q22 135 66 140"
                : "M66 117Q27 137 55 150Q70 151 79 131"
            }
          />
          <path
            d={
              joy || mood === "wave"
                ? "M139 112Q181 70 184 100Q185 124 144 140"
                : "M139 113Q174 134 151 148Q136 151 124 127"
            }
          />
          <path d="M43 67 Q32 42 49 24 Q65 22 82 41 Q103 36 127 41 Q144 22 159 27 Q174 42 162 70 C185 120 142 130 102 130 C47 130 18 111 43 67Z" />
        </g>
        <path
          d="M48 58Q44 43 53 35L70 47ZM138 48L155 37Q163 46 156 60Z"
          fill="#c86a42"
        />
        <path
          d="M48 93Q55 76 72 84Q100 103 130 85Q157 75 160 99Q156 122 102 124Q51 122 48 93"
          fill="#fff3d3"
        />
        <g fill="#372936">
          {[75, 131].map((x) =>
            joy ? (
              <path
                key={x}
                d={`M${x - 8} 79q8-15 16 0`}
                stroke="#372936"
                strokeWidth="5"
                fill="none"
                strokeLinecap="round"
              />
            ) : (
              <g key={x}>
                <ellipse cx={x} cy="77" rx="7" ry="10" />
                <circle
                  cx={x + (think ? 2 : -2)}
                  cy="73"
                  r="2.8"
                  fill="white"
                />
              </g>
            ),
          )}
          <path d="M96 90Q103 86 110 90Q104 102 96 90Z" />
          {mood === "wow" ? (
            <ellipse cx="103" cy="105" rx="5" ry="6" />
          ) : (
            <path
              d="M92 100q6 9 11 0q6 9 12 0"
              stroke="#452c26"
              fill="none"
              strokeWidth="3"
              strokeLinecap="round"
            />
          )}
        </g>
        <g fill="#ff8f79">
          <ellipse cx="60" cy="93" rx="9" ry="5" />
          <ellipse cx="146" cy="93" rx="9" ry="5" />
        </g>
        <path
          d="M59 120Q98 138 146 119Q154 130 143 135L150 155L131 151L124 139Q52 142 59 120"
          fill="#31bd88"
          stroke="#157a5e"
          strokeWidth="3"
        />
        <path
          d="M100 39Q74 35 78 16Q98 14 100 39Q100 9 128 7Q128 32 100 39"
          fill="#47c37a"
          stroke="#20825a"
          strokeWidth="3"
        />
      </g>
      <path
        d="M23 48l4 10 9 3-9 4-4 10-3-10-10-4 10-3ZM175 12l3 9 9 3-9 3-3 9-3-9-9-3 9-3Z"
        fill="#ffbc39"
      />
    </svg>
  );
}

export function Stamp({ id }: { id: string }) {
  const color: Record<string, string> = {
    python: "#2872bb",
    english: "#ea7056",
    frontend: "#845bc3",
    security: "#15926f",
  };
  return (
    <svg className={"stamp " + id} viewBox="0 0 92 80" aria-hidden>
      <g
        transform="rotate(-8 46 40)"
        stroke={color[id]}
        strokeWidth="3.5"
        strokeLinejoin="round"
        strokeLinecap="round"
      >
        {id === "python" ? (
          <>
            <rect x="13" y="13" width="65" height="53" rx="10" fill="#fff" />
            <path fill="#72c7ff" d="M13 28V21Q13 13 23 13H68Q78 13 78 22V28Z" />
            <path d="m26 39 8 7-8 7m20 0h14M23 21h1m8 0h1" fill="none" />
          </>
        ) : id === "english" ? (
          <>
            <path d="M28 25H79V60H68V72L54 60H28Z" fill="#ffd468" />
            <path d="M10 12H64V48H34L21 59V48H10Z" fill="white" />
            <text
              x="23"
              y="38"
              stroke="none"
              fill="#dc654c"
              fontSize="23"
              fontWeight="900"
            >
              Hi!
            </text>
          </>
        ) : id === "security" ? (
          <>
            <path
              d="M45 7Q59 18 74 18Q78 57 45 72Q12 57 16 18Q31 18 45 7Z"
              fill="#77deb1"
            />
            <path
              d="M31 38l10 10 18-21"
              fill="none"
              stroke="white"
              strokeWidth="7"
            />
          </>
        ) : (
          <>
            <path d="M9 47l36 20 37-20M9 36l36 20 37-20" fill="none" />
            <path d="M9 25L45 6l37 19-37 19Z" fill="#c3a7ff" />
            <path d="M38 25h15" stroke="white" />
          </>
        )}
      </g>
      <path fill="#f8b92c" d="M78 2l3 8 8 3-8 3-3 8-3-8-8-3 8-3Z" />
    </svg>
  );
}
