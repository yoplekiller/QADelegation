// A3 변형 결함(dev) 후보 찾기 — TS 소스의 연산자 한 곳만 바꾸는 변형 위치를 JSON 으로 출력.
// 사용: node ts_mutants.cjs <앱 작업 폴더> <파일 상대경로...>
// typescript 는 앱 작업 폴더의 node_modules 에서 불러온다(QADF 레포에 의존성 추가 안 함).
// 이 파일은 결함 위치를 알게 되므로 AI 쪽(qadf/agents, prompts)에서 읽지 않는다.
const path = require("path");
const fs = require("fs");
const [, , appDir, ...files] = process.argv;
const ts = require(require.resolve("typescript", { paths: [appDir] }));
const K = ts.SyntaxKind;

const ROR = { [K.LessThanToken]: "<=", [K.LessThanEqualsToken]: "<", [K.GreaterThanToken]: ">=",
  [K.GreaterThanEqualsToken]: ">", [K.EqualsEqualsEqualsToken]: "!==", [K.ExclamationEqualsEqualsToken]: "===" };
const AOR = { [K.PlusToken]: "-", [K.MinusToken]: "+", [K.AsteriskToken]: "/", [K.SlashToken]: "*" };
const LCR = { [K.AmpersandAmpersandToken]: "||", [K.BarBarToken]: "&&" };

const out = [];
for (const rel of files) {
  const src = fs.readFileSync(path.join(appDir, rel), "utf8");
  const sf = ts.createSourceFile(rel, src, ts.ScriptTarget.Latest, true);
  const fnName = (n) => {
    for (let p = n.parent; p; p = p.parent) {
      if ((ts.isFunctionDeclaration(p) || ts.isMethodDeclaration(p)) && p.name) return p.name.text;
      if (ts.isVariableDeclaration(p) && p.name && ts.isIdentifier(p.name)) return p.name.text;
    }
    return "(top)";
  };
  const visit = (n) => {
    const text = () => n.getText(sf);
    const base = { file: rel, start: n.getStart(sf), end: n.getEnd(), func: fnName(n),
      line: sf.getLineAndCharacterOfPosition(n.getStart(sf)).line + 1 };
    if (!text().includes("qadfFault") && !ts.isImportDeclaration(n)) {
      if (ts.isBinaryExpression(n)) {
        const k = n.operatorToken.kind;
        const op = n.operatorToken.getText(sf);
        const left = n.left.getText(sf), right = n.right.getText(sf);
        const table = ROR[k] ? ["ROR", ROR] : AOR[k] ? ["AOR", AOR] : LCR[k] ? ["LCR", LCR] : null;
        // 문자열 이어붙이기(+)는 계산 결함이 아니므로 뺀다
        const isStr = k === K.PlusToken && (/["'`]/.test(left + right));
        if (table && !isStr) {
          const mutOp = table[1][k];
          out.push({ ...base, op: table[0], orig: text(), mutated: `${left} ${mutOp} ${right}`, from: op, to: mutOp,
            op_at: n.operatorToken.getStart(sf) - n.getStart(sf) });
        }
      } else if (ts.isPrefixUnaryExpression(n) && n.operator === K.ExclamationToken) {
        out.push({ ...base, op: "UOI", orig: text(), mutated: `Boolean(${n.operand.getText(sf)})`, from: "!", to: "" });
      } else if (ts.isNumericLiteral(n) && ts.isBinaryExpression(n.parent) && ROR[n.parent.operatorToken.kind]) {
        out.push({ ...base, op: "CRP", orig: text(), mutated: String(Number(n.text) + 1), from: n.text, to: String(Number(n.text) + 1) });
      }
    }
    ts.forEachChild(n, visit);
  };
  visit(sf);
}
process.stdout.write(JSON.stringify(out));
