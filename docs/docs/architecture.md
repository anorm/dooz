```mermaid
C4Context
    title dooz system architecture
    Person(developer, "Developer")
    System_Boundary(dooz, "Dooz") {
        Container(frontend, "Frontend", "sveltekit / typescript", "Presents a kanban workspace for project and tasks")
        Container(backend, "Backend", "fastapi / python")
        ContainerDb(db, "Database", "sqlite")

        Rel(frontend, backend, "Uses", "REST/HTTP")
        Rel(backend, db, "Holds state in")
    }

    Rel(developer, frontend, "Works with projects and tasks in", "Web / HTTP")

    %% Colours from the visual design (visual-design.md).
    UpdateElementStyle(developer, $bgColor="#1C1430", $borderColor="#1C1430", $fontColor="#FFFFFF")
    UpdateElementStyle(frontend, $bgColor="#7244EF", $borderColor="#5E30D9", $fontColor="#FFFFFF")
    UpdateElementStyle(backend, $bgColor="#7244EF", $borderColor="#5E30D9", $fontColor="#FFFFFF")
    UpdateElementStyle(db, $bgColor="#5E30D9", $borderColor="#4C27AF", $fontColor="#FFFFFF")
    UpdateRelStyle(developer, frontend, $textColor="#746B8A", $lineColor="#746B8A")
    UpdateRelStyle(frontend, backend, $textColor="#746B8A", $lineColor="#746B8A")
    UpdateRelStyle(backend, db, $textColor="#746B8A", $lineColor="#746B8A")
```
