function createReportController({ financialReport }) {
    return {
        async financialReport(req, res) {
            res.json(await financialReport.build());
        },
    };
}

module.exports = { createReportController };
