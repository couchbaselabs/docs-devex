function addAirlines(airlines) {
    N1QL("BEGIN WORK");    // <.>

    try {
        for (const a of airlines) {
            N1QL("INSERT INTO `travel-sample`.`inventory`.`airline` VALUES ($1, " +
                "{\"id\": $2, \"type\": \"airline\", \"name\": $3, " +
                "\"callsign\": $4, \"country\": $5})",
                ["airline_" + a.id, a.id, a.name, a.callsign, a.country]);    // <.>
        }
    } catch (err) {
        try {
            N1QL("ROLLBACK WORK");    // <.>
        } catch (rollbackErr) {}
        throw err;
    }

    N1QL("COMMIT WORK");    // <.>
    return {"inserted": airlines.length};
}
