from domestic import *
import table


def lights():
    area(
        "Warm light off the floor",
        (0.422, -2.171, 1.038),
        (1.893, -0.55, 1.339),
        0.512,
        1.612,
        1.247,
        (1.0, 0.902, 0.781),
    )
    # Broad bounce from lime walls and tile. Strengths in Blender's scene units.
    area(
        "Window reflection • dining",
        (0, -1.13, 2.42),
        (-0.33, -4.86, 0.6),
        0.85,
        2.3,
        1.91,
        (0.947, 0.949, 1.0),
    )
    area(
        "East window bounce",
        (4.76, -4.21, 2.16),
        (2.86, -5.127, 0.82),
        1.43,
        1.62,
        1.77,
        (1.0, 0.96, 0.864),
    )


def build():
    log("Interior")
    if not hasattr(M, "vine"):
        mats()
    finishes()
    lights()
    table.build()
    import kitchen

    kitchen.build()
    import hall

    hall.build()
    import porch

    porch.build()
    if part("garden"):
        import traces

        traces.build()
        import walker

        walker.build()
    flush()
    log("Inside complete")
