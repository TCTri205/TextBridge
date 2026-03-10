export function AppShell(props: { title: string; subtitle: string; items: readonly string[] }) {
  return (
    <main>
      <h1>{props.title}</h1>
      <p>{props.subtitle}</p>
      <ul>
        {props.items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </main>
  );
}
