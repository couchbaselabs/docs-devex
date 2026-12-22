function deactivateAirlines(country) {
    N1QL("BEGIN WORK");    // <.>

    try {
        var q = N1QL("SELECT RAW META().id FROM `travel-sample`.`inventory`.`airline` " +
            "WHERE country = $1", [country]);
        var ids = [];
        for (const id of q) {    // <.>
            ids.push(id);
        }
        q.close();    // <.>

        for (const id of ids) {
            N1QL("UPDATE `travel-sample`.`inventory`.`airline` USE KEYS $1 " +
                "SET active = false", [id]);    // <.>
        }
    } catch (err) {
        try {
            N1QL("ROLLBACK WORK");
        } catch (rollbackErr) {}
        throw err;
    }

    N1QL("COMMIT WORK");    // <.>
    return {"deactivated": ids.length};
}
